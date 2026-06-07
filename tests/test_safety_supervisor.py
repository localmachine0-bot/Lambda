from typing import List

from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData
from backend.domain.pixhawk_bridge import DummyPixhawkBridge
from backend.domain.safety_supervisor import SafetySupervisor


def test_safety_supervisor_initial_state() -> None:
    supervisor = SafetySupervisor()
    assert supervisor.safety_status.failsafe_active is False
    assert supervisor.safety_status.airspeed_limit_exceeded is False
    assert supervisor.safety_status.altitude_limit_exceeded is False
    assert supervisor.safety_status.tilt_mismatch_detected is False


def test_safety_supervisor_airspeed_limit() -> None:
    supervisor = SafetySupervisor(max_airspeed=10.0)
    telemetry = TelemetryData(airspeed=15.0, altitude=10.0)
    rotor_states: List[RotorState] = []
    status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert status.airspeed_limit_exceeded is True
    assert status.failsafe_active is True


def test_safety_supervisor_altitude_limit() -> None:
    supervisor = SafetySupervisor(min_altitude=5.0, max_altitude=50.0)
    telemetry = TelemetryData(airspeed=5.0, altitude=60.0)
    rotor_states: List[RotorState] = []
    status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert status.altitude_limit_exceeded is True
    assert status.failsafe_active is True


def test_safety_supervisor_tilt_mismatch() -> None:
    supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
    telemetry = TelemetryData(airspeed=5.0, altitude=10.0)
    rotor_states = [
        RotorState(rotor_id=0, current_tilt=0.0),
        RotorState(rotor_id=1, current_tilt=10.0),
    ]
    status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert status.tilt_mismatch_detected is True
    assert status.failsafe_active is True


def test_safety_supervisor_no_mismatch_in_lift_and_cruise() -> None:
    supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
    telemetry = TelemetryData(airspeed=5.0, altitude=10.0)
    rotor_states = [
        RotorState(rotor_id=0, current_tilt=90.0),
        RotorState(rotor_id=1, current_tilt=0.0),
    ]
    # In LIFT_AND_CRUISE, tilt mismatch is ignored
    status = supervisor.check_safety(telemetry, rotor_states, FlightMode.LIFT_AND_CRUISE)
    assert status.tilt_mismatch_detected is False
    assert status.failsafe_active is False


def test_safety_supervisor_no_mismatch_in_transition() -> None:
    supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
    telemetry = TelemetryData(airspeed=5.0, altitude=10.0)
    rotor_states = [
        RotorState(rotor_id=0, current_tilt=45.0),
        RotorState(rotor_id=1, current_tilt=0.0),
    ]
    # In ASYNC_TILT_TRANSITION, tilt mismatch is ignored
    status = supervisor.check_safety(telemetry, rotor_states, FlightMode.ASYNC_TILT_TRANSITION)
    assert status.tilt_mismatch_detected is False
    assert status.failsafe_active is False


def test_is_safe_to_transition_safe() -> None:
    supervisor = SafetySupervisor()
    safety_status = SafetyStatus()
    assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is True


def test_is_safe_to_transition_unsafe() -> None:
    supervisor = SafetySupervisor()
    safety_status = SafetyStatus(failsafe_active=True)
    assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is False


def test_is_safe_to_transition_tilt_mismatch() -> None:
    """Test that mode transition is rejected if tilt mismatch is detected."""
    supervisor = SafetySupervisor()
    safety_status = SafetyStatus(tilt_mismatch_detected=True)
    assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is False


def test_is_safe_to_transition_failsafe_blocks_transition() -> None:
    """Test that mode transition is rejected if failsafe is active."""
    supervisor = SafetySupervisor()
    safety_status = SafetyStatus(failsafe_active=True)
    assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is False


def test_is_safe_to_transition_tilt_mismatch_blocks_transition() -> None:
    """Test that mode transition is rejected if tilt mismatch is detected."""
    supervisor = SafetySupervisor()
    safety_status = SafetyStatus(tilt_mismatch_detected=True)
    assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is False


def test_dummy_bridge_safety_check() -> None:
    bridge = DummyPixhawkBridge()
    bridge.start()
    try:
        bridge.step()
        assert bridge.safety_status.failsafe_active is False
        assert bridge.allow_output is True

        # Override telemetry to trigger airspeed limit
        bridge._telemetry_override = True
        bridge.telemetry = TelemetryData(
            airspeed=25.0, altitude=10.0, current_mode=FlightMode.MULTICOPTER
        )
        bridge._check_safety()
        assert bridge.safety_status.airspeed_limit_exceeded is True
        assert bridge.safety_status.failsafe_active is True
        assert bridge.allow_output is False

        # Thrusts should be immediately zeroed
        for rotor in bridge.rotor_states:
            assert rotor.thrust == 0.0

        # Further command updates should also be forced to zero thrust
        bridge.set_control_intents(throttle=0.8)
        for rotor in bridge.rotor_states:
            assert rotor.thrust == 0.0
    finally:
        bridge.stop()


def test_mode_transition_rejected_on_tilt_mismatch() -> None:
    """Test that mode transition is rejected if tilt mismatch is detected."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.set_mode(FlightMode.MULTICOPTER)

    # Simulate tilt mismatch by setting different tilts
    bridge.rotor_states[0].current_tilt = 95.0
    bridge.rotor_states[1].current_tilt = 85.0
    bridge._check_safety()

    safety = bridge.get_safety_status()
    assert safety.tilt_mismatch_detected is True
    assert safety.failsafe_active is True

    # Try to transition to FIXED_WING
    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is False
    assert bridge.current_mode == FlightMode.MULTICOPTER


def test_mode_transition_rejected_on_failsafe() -> None:
    """Test that mode transition is rejected if failsafe is active."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.set_mode(FlightMode.MULTICOPTER)

    # Simulate failsafe by setting airspeed limit exceeded
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 25.0})
    bridge._check_safety()

    safety = bridge.get_safety_status()
    assert safety.failsafe_active is True

    # Try to transition to FIXED_WING
    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is False
    assert bridge.current_mode == FlightMode.MULTICOPTER

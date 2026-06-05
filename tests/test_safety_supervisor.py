import pytest

from backend.domain.models import FlightMode, RotorState, TelemetryData
from backend.domain.pixhawk_bridge import SafetySupervisor


@pytest.fixture
def supervisor() -> SafetySupervisor:
    """Create a SafetySupervisor instance for testing."""
    return SafetySupervisor(
        max_airspeed=20.0,
        min_altitude=0.0,
        max_altitude=100.0,
        max_tilt_mismatch=5.0,
    )


def test_check_safety_airspeed_exceeded(supervisor: SafetySupervisor) -> None:
    """Test that airspeed limit exceeded is detected."""
    telemetry = TelemetryData(airspeed=25.0)
    rotor_states = [RotorState(rotor_id=0, current_tilt=0.0)]
    safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert safety_status.airspeed_limit_exceeded
    assert safety_status.failsafe_active


def test_check_safety_altitude_exceeded(supervisor: SafetySupervisor) -> None:
    """Test that altitude limit exceeded is detected."""
    telemetry = TelemetryData(altitude=110.0)
    rotor_states = [RotorState(rotor_id=0, current_tilt=0.0)]
    safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert safety_status.altitude_limit_exceeded
    assert safety_status.failsafe_active


def test_check_safety_tilt_mismatch(supervisor: SafetySupervisor) -> None:
    """Test that tilt mismatch is detected in MULTICOPTER mode."""
    telemetry = TelemetryData()
    rotor_states = [
        RotorState(rotor_id=0, current_tilt=0.0),
        RotorState(rotor_id=1, current_tilt=10.0),
    ]
    safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert safety_status.tilt_mismatch_detected
    assert safety_status.failsafe_active


def test_check_safety_no_tilt_mismatch_in_async_transition(supervisor: SafetySupervisor) -> None:
    """Test that tilt mismatch is NOT detected in ASYNC_TILT_TRANSITION mode."""
    telemetry = TelemetryData()
    rotor_states = [
        RotorState(rotor_id=0, current_tilt=0.0),
        RotorState(rotor_id=1, current_tilt=90.0),
    ]
    safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.ASYNC_TILT_TRANSITION)
    assert not safety_status.tilt_mismatch_detected
    assert not safety_status.failsafe_active


def test_check_safety_no_tilt_mismatch_in_lift_and_cruise(supervisor: SafetySupervisor) -> None:
    """Test that tilt mismatch is NOT detected in LIFT_AND_CRUISE mode."""
    telemetry = TelemetryData()
    rotor_states = [
        RotorState(rotor_id=0, current_tilt=0.0),
        RotorState(rotor_id=1, current_tilt=90.0),
    ]
    safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.LIFT_AND_CRUISE)
    assert not safety_status.tilt_mismatch_detected
    assert not safety_status.failsafe_active


def test_is_safe_to_transition_true(supervisor: SafetySupervisor) -> None:
    """Test that it is safe to transition when no failsafe is active."""
    safety_status = supervisor.check_safety(
        TelemetryData(), [RotorState(rotor_id=0, current_tilt=0.0)], FlightMode.MULTICOPTER
    )
    assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status)


def test_is_safe_to_transition_false(supervisor: SafetySupervisor) -> None:
    """Test that it is NOT safe to transition when failsafe is active."""
    telemetry = TelemetryData(airspeed=25.0)
    rotor_states = [RotorState(rotor_id=0, current_tilt=0.0)]
    safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
    assert not supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status)

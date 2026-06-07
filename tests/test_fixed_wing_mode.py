from typing import Any, cast

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


def test_fixed_wing_mode_tilt() -> None:
    """Test that Fixed-Wing mode sets all rotor tilts to 0 degrees."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    # Set temporary values to satisfy entry conditions
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is True

    telemetry = bridge.get_telemetry()
    for rotor in telemetry.rotor_states:
        assert rotor.tilt == 0.0, f"Rotor {rotor.rotor_id} tilt should be 0.0, got {rotor.tilt}"
        assert rotor.current_tilt == 0.0, f"Rotor {rotor.rotor_id} current_tilt should be 0.0, got {rotor.current_tilt}"
        assert rotor.target_tilt == 0.0, f"Rotor {rotor.rotor_id} target_tilt should be 0.0, got {rotor.target_tilt}"


def test_fixed_wing_mode_outer_tilt_is_zero() -> None:
    """Test that outer rotor tilts are exactly 0.0 degrees in FIXED_WING mode (Phase 6 goal)."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is True

    telemetry = bridge.get_telemetry()
    # Outer rotors are 0, 1, 6, 7
    for rotor in telemetry.rotor_states:
        if rotor.rotor_id in (0, 1, 6, 7):
            assert rotor.tilt == 0.0, f"Outer Rotor {rotor.rotor_id} tilt should be 0.0, got {rotor.tilt}"
            assert rotor.current_tilt == 0.0, f"Outer Rotor {rotor.rotor_id} current_tilt should be 0.0, got {rotor.current_tilt}"
            assert rotor.target_tilt == 0.0, f"Outer Rotor {rotor.rotor_id} target_tilt should be 0.0, got {rotor.target_tilt}"


def test_fixed_wing_mode_thrust() -> None:
    """Test that Fixed-Wing mode distributes thrust to outer rotors, leaving inner rotors at 0.0 (IDLE)."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)

    telemetry = bridge.get_telemetry()
    for rotor in telemetry.rotor_states:
        if rotor.rotor_id in (0, 1, 6, 7):
            assert abs(rotor.thrust - 0.25) < 1e-9, f"Outer Rotor {rotor.rotor_id} thrust should be 0.25, got {rotor.thrust}"
        else:
            assert rotor.thrust == 0.0, f"Inner Rotor {rotor.rotor_id} thrust should be 0.0, got {rotor.thrust}"


def test_fixed_wing_mode_airspeed() -> None:
    """Test that Fixed-Wing mode sets appropriate airspeed."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)

    telemetry = bridge.get_telemetry()
    assert telemetry.airspeed == 15.0, f"Airspeed should be 15.0, got {telemetry.airspeed}"


def test_fixed_wing_mode_altitude() -> None:
    """Test that Fixed-Wing mode sets appropriate altitude."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)

    telemetry = bridge.get_telemetry()
    assert telemetry.altitude == 50.0, f"Altitude should be 50.0, got {telemetry.altitude}"


def test_fixed_wing_mode_phase_values() -> None:
    """Test that outer rotors have phase=1.0 (THRUST) and inner rotors have phase=0.0 (IDLE)."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)

    telemetry = bridge.get_telemetry()
    for rotor in telemetry.rotor_states:
        if rotor.rotor_id in (0, 1, 6, 7):
            assert rotor.phase == 1.0, f"Outer Rotor {rotor.rotor_id} phase should be 1.0, got {rotor.phase}"
        else:
            assert rotor.phase == 0.0, f"Inner Rotor {rotor.rotor_id} phase should be 0.0, got {rotor.phase}"


def test_fixed_wing_mode_transition_from_multicopter() -> None:
    """Test transition from MULTICOPTER to FIXED_WING."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    # Start in MULTICOPTER mode
    assert bridge.current_mode == FlightMode.MULTICOPTER

    # Set telemetry to satisfy FIXED_WING entry conditions
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})

    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is True
    assert cast(Any, bridge.current_mode) == FlightMode.FIXED_WING


def test_fixed_wing_mode_transition_rejection_low_airspeed() -> None:
    """Test that FIXED_WING mode transition is rejected if airspeed is too low."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    # Set telemetry with low airspeed
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 10.0, "altitude": 10.0})

    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is False
    # Mode should not have changed
    assert cast(Any, bridge.current_mode) is FlightMode.MULTICOPTER


def test_fixed_wing_mode_transition_rejection_low_altitude() -> None:
    """Test that FIXED_WING mode transition is rejected if altitude is too low."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    # Set telemetry with low altitude
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 5.0})

    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is False
    # Mode should not have changed
    assert cast(Any, bridge.current_mode) is FlightMode.MULTICOPTER


def test_fixed_wing_mode_transition_rejection_failsafe() -> None:
    """Test that FIXED_WING mode transition is rejected if failsafe is active."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    # Set telemetry to satisfy entry conditions but activate failsafe
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.safety_status.failsafe_active = True

    success = bridge.set_mode(FlightMode.FIXED_WING)
    assert success is False
    # Mode should not have changed
    assert cast(Any, bridge.current_mode) is FlightMode.MULTICOPTER


def test_fixed_wing_mode_safety_status() -> None:
    """Test that safety status is clear in normal FIXED_WING mode."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)
    bridge._check_safety()

    safety = bridge.get_safety_status()
    assert safety.failsafe_active is False
    assert safety.airspeed_limit_exceeded is False
    assert safety.altitude_limit_exceeded is False
    assert safety.tilt_mismatch_detected is False


def test_fixed_wing_mode_tilt_mismatch_not_detected() -> None:
    """Test that tilt mismatch is not detected in FIXED_WING mode since all tilts are 0."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)
    bridge._check_safety()

    safety = bridge.get_safety_status()
    assert safety.tilt_mismatch_detected is False
    assert safety.failsafe_active is False


def test_fixed_wing_mode_outer_tilt_deg_is_zero() -> None:
    """Test that outer rotor tilt_deg is exactly 0.0 in FIXED_WING mode (Phase 6 goal)."""
    bridge = DummyPixhawkBridge(num_rotors=8)
    bridge._telemetry_override = True
    bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
    bridge.set_mode(FlightMode.FIXED_WING)

    telemetry = bridge.get_telemetry()
    # Outer rotors are 0, 1, 6, 7
    for rotor in telemetry.rotor_states:
        if rotor.rotor_id in (0, 1, 6, 7):
            assert rotor.tilt == 0.0, f"Outer Rotor {rotor.rotor_id} tilt_deg should be 0.0, got {rotor.tilt}"
            assert rotor.current_tilt == 0.0, f"Outer Rotor {rotor.rotor_id} current_tilt should be 0.0, got {rotor.current_tilt}"
            assert rotor.target_tilt == 0.0, f"Outer Rotor {rotor.rotor_id} target_tilt should be 0.0, got {rotor.target_tilt}"

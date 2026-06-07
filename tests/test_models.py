from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData


def test_flight_mode_enum() -> None:
    """Test FlightMode enum values."""
    assert FlightMode.MULTICOPTER.value == "MULTICOPTER"
    assert FlightMode.ASYNC_TILT_TRANSITION.value == "ASYNC_TILT_TRANSITION"
    assert FlightMode.LIFT_AND_CRUISE.value == "LIFT_AND_CRUISE"
    assert FlightMode.FIXED_WING.value == "FIXED_WING"


def test_rotor_state_defaults() -> None:
    """Test RotorState default values."""
    rotor = RotorState(rotor_id=0)
    assert rotor.phase == 0.0
    assert rotor.tilt == 0.0
    assert rotor.thrust == 0.0
    assert rotor.target_tilt == 0.0
    assert rotor.current_tilt == 0.0


def test_telemetry_data_defaults() -> None:
    """Test TelemetryData default values."""
    telemetry = TelemetryData()
    assert telemetry.airspeed == 0.0
    assert telemetry.altitude == 0.0
    assert telemetry.battery_voltage == 0.0
    assert telemetry.current_mode == FlightMode.MULTICOPTER
    assert telemetry.rotor_states == []


def test_safety_status_defaults() -> None:
    """Test SafetyStatus default values."""
    safety = SafetyStatus()
    assert safety.failsafe_active is False
    assert safety.airspeed_limit_exceeded is False
    assert safety.altitude_limit_exceeded is False
    assert safety.tilt_mismatch_detected is False

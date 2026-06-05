from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData
from backend.domain.pixhawk_bridge import SafetySupervisor


class TestSafetySupervisor:
    """Tests for the SafetySupervisor class."""

    def test_initial_safety_status(self) -> None:
        """Test initial safety status."""
        supervisor = SafetySupervisor()
        telemetry = TelemetryData()
        rotor_states = [RotorState(rotor_id=0)]
        status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        assert status.failsafe_active is False
        assert status.airspeed_limit_exceeded is False
        assert status.altitude_limit_exceeded is False
        assert status.tilt_mismatch_detected is False

    def test_airspeed_limit_exceeded(self) -> None:
        """Test that airspeed limit exceeded is detected."""
        supervisor = SafetySupervisor(max_airspeed=10.0)
        telemetry = TelemetryData(airspeed=15.0)
        rotor_states = [RotorState(rotor_id=0)]
        status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        assert status.airspeed_limit_exceeded is True
        assert status.failsafe_active is True

    def test_altitude_limit_exceeded_high(self) -> None:
        """Test that altitude limit exceeded is detected when altitude is too high."""
        supervisor = SafetySupervisor(max_altitude=50.0)
        telemetry = TelemetryData(altitude=60.0)
        rotor_states = [RotorState(rotor_id=0)]
        status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        assert status.altitude_limit_exceeded is True
        assert status.failsafe_active is True

    def test_altitude_limit_exceeded_low(self) -> None:
        """Test that altitude limit exceeded is detected when altitude is too low."""
        supervisor = SafetySupervisor(min_altitude=5.0)
        telemetry = TelemetryData(altitude=2.0)
        rotor_states = [RotorState(rotor_id=0)]
        status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        assert status.altitude_limit_exceeded is True
        assert status.failsafe_active is True

    def test_tilt_mismatch_detected(self) -> None:
        """Test that tilt mismatch is detected."""
        supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
        telemetry = TelemetryData()
        rotor_states = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=10.0),
        ]
        status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        assert status.tilt_mismatch_detected is True
        assert status.failsafe_active is True

    def test_no_tilt_mismatch_in_lift_and_cruise(self) -> None:
        """Test that tilt mismatch is not detected in LIFT_AND_CRUISE mode."""
        supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
        telemetry = TelemetryData()
        rotor_states = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=90.0),
        ]
        status = supervisor.check_safety(telemetry, rotor_states, FlightMode.LIFT_AND_CRUISE)
        assert status.tilt_mismatch_detected is False
        assert status.failsafe_active is False

    def test_is_safe_to_transition_safe(self) -> None:
        """Test that transition is safe when no safety issues."""
        supervisor = SafetySupervisor()
        safety_status = SafetyStatus()
        assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is True

    def test_is_safe_to_transition_unsafe(self) -> None:
        """Test that transition is blocked when safety issues exist."""
        supervisor = SafetySupervisor()
        safety_status = SafetyStatus(failsafe_active=True)
        assert supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status) is False

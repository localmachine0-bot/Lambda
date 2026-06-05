import unittest

from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData
from backend.domain.pixhawk_bridge import DummyPixhawkBridge, SafetySupervisor


class TestSafetySupervisor(unittest.TestCase):
    """Test cases for the SafetySupervisor class."""

    def setUp(self) -> None:
        self.supervisor = SafetySupervisor(
            max_airspeed=20.0,
            min_altitude=0.0,
            max_altitude=100.0,
            max_tilt_mismatch=5.0,
        )

    def test_check_safety_airspeed_exceeded(self) -> None:
        telemetry = TelemetryData(airspeed=25.0, altitude=50.0)
        rotor_states = [RotorState(rotor_id=0, current_tilt=0.0)]
        status = self.supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        self.assertTrue(status.airspeed_limit_exceeded)
        self.assertTrue(status.failsafe_active)

    def test_check_safety_altitude_exceeded(self) -> None:
        telemetry = TelemetryData(airspeed=10.0, altitude=110.0)
        rotor_states = [RotorState(rotor_id=0, current_tilt=0.0)]
        status = self.supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        self.assertTrue(status.altitude_limit_exceeded)
        self.assertTrue(status.failsafe_active)

    def test_check_safety_tilt_mismatch(self) -> None:
        telemetry = TelemetryData(airspeed=10.0, altitude=50.0)
        rotor_states = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=10.0),
        ]
        status = self.supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        self.assertTrue(status.tilt_mismatch_detected)
        self.assertTrue(status.failsafe_active)

    def test_check_safety_lift_and_cruise_no_mismatch(self) -> None:
        telemetry = TelemetryData(airspeed=10.0, altitude=50.0)
        rotor_states = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=90.0),
        ]
        status = self.supervisor.check_safety(telemetry, rotor_states, FlightMode.LIFT_AND_CRUISE)
        self.assertFalse(status.tilt_mismatch_detected)
        self.assertFalse(status.failsafe_active)

    def test_is_safe_to_transition(self) -> None:
        safe_status = SafetyStatus(failsafe_active=False)
        unsafe_status = SafetyStatus(failsafe_active=True)
        self.assertTrue(self.supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safe_status))
        self.assertFalse(self.supervisor.is_safe_to_transition(FlightMode.FIXED_WING, unsafe_status))


class TestDummyPixhawkBridgeSafety(unittest.TestCase):
    """Test cases for Safety Supervisor integration in DummyPixhawkBridge."""

    def setUp(self) -> None:
        self.bridge = DummyPixhawkBridge(
            num_rotors=8,
            max_airspeed=20.0,
            min_altitude=0.0,
            max_altitude=100.0,
            max_tilt_mismatch=5.0,
        )

    def test_initial_safety_status(self) -> None:
        status = self.bridge.get_safety_status()
        self.assertFalse(status.failsafe_active)
        self.assertFalse(status.airspeed_limit_exceeded)
        self.assertFalse(status.altitude_limit_exceeded)
        self.assertFalse(status.tilt_mismatch_detected)

    def test_set_mode_blocked_by_safety(self) -> None:
        # Override telemetry to trigger safety limit
        self.bridge._telemetry_override = True
        self.bridge.telemetry.airspeed = 25.0  # Exceed max_airspeed
        self.bridge._check_safety()

        # Try to change mode
        success = self.bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False

    def test_set_mode_safe(self) -> None:
        # Ensure telemetry is within limits
        self.bridge._telemetry_override = True
        self.bridge.telemetry.airspeed = 10.0
        self.bridge.telemetry.altitude = 50.0
        self.bridge._check_safety()

        # Change mode should succeed
        success = self.bridge.set_mode(FlightMode.FIXED_WING)
        assert success is True
        self.assertEqual(self.bridge.current_mode, FlightMode.FIXED_WING)


if __name__ == "__main__":
    unittest.main()

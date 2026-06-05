import unittest
from typing import List

from backend.domain.models import FlightMode, RotorState, SafetyStatus, TelemetryData
from backend.domain.pixhawk_bridge import DummyPixhawkBridge, SafetySupervisor


class TestSafetySupervisor(unittest.TestCase):
    """Tests for the SafetySupervisor class."""

    def test_initial_safety_status(self) -> None:
        """Test that initial safety status is all clear."""
        supervisor = SafetySupervisor()
        self.assertFalse(supervisor.safety_status.failsafe_active)
        self.assertFalse(supervisor.safety_status.airspeed_limit_exceeded)
        self.assertFalse(supervisor.safety_status.altitude_limit_exceeded)
        self.assertFalse(supervisor.safety_status.tilt_mismatch_detected)

    def test_airspeed_limit_exceeded(self) -> None:
        """Test that airspeed limit exceeded is detected."""
        supervisor = SafetySupervisor(max_airspeed=10.0)
        telemetry = TelemetryData(airspeed=15.0)
        rotor_states: List[RotorState] = [RotorState(rotor_id=0, current_tilt=0.0)]
        safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        self.assertTrue(safety_status.airspeed_limit_exceeded)
        self.assertTrue(safety_status.failsafe_active)

    def test_altitude_limit_exceeded(self) -> None:
        """Test that altitude limit exceeded is detected."""
        supervisor = SafetySupervisor(min_altitude=5.0, max_altitude=50.0)
        telemetry = TelemetryData(altitude=60.0)
        rotor_states: List[RotorState] = [RotorState(rotor_id=0, current_tilt=0.0)]
        safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        self.assertTrue(safety_status.altitude_limit_exceeded)
        self.assertTrue(safety_status.failsafe_active)

    def test_tilt_mismatch_detected(self) -> None:
        """Test that tilt mismatch is detected."""
        supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
        telemetry = TelemetryData()
        rotor_states: List[RotorState] = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=10.0),
        ]
        safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.MULTICOPTER)
        self.assertTrue(safety_status.tilt_mismatch_detected)
        self.assertTrue(safety_status.failsafe_active)

    def test_tilt_mismatch_not_detected_in_lift_and_cruise(self) -> None:
        """Test that tilt mismatch is not detected in LIFT_AND_CRUISE mode."""
        supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
        telemetry = TelemetryData()
        rotor_states: List[RotorState] = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=90.0),
        ]
        safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.LIFT_AND_CRUISE)
        self.assertFalse(safety_status.tilt_mismatch_detected)
        self.assertFalse(safety_status.failsafe_active)

    def test_tilt_mismatch_not_detected_in_async_transition(self) -> None:
        """Test that tilt mismatch is not detected in ASYNC_TILT_TRANSITION mode."""
        supervisor = SafetySupervisor(max_tilt_mismatch=5.0)
        telemetry = TelemetryData()
        rotor_states: List[RotorState] = [
            RotorState(rotor_id=0, current_tilt=0.0),
            RotorState(rotor_id=1, current_tilt=45.0),
        ]
        safety_status = supervisor.check_safety(telemetry, rotor_states, FlightMode.ASYNC_TILT_TRANSITION)
        self.assertFalse(safety_status.tilt_mismatch_detected)
        self.assertFalse(safety_status.failsafe_active)

    def test_is_safe_to_transition_when_safe(self) -> None:
        """Test that transition is safe when no safety limits are exceeded."""
        supervisor = SafetySupervisor()
        safety_status = SafetyStatus()
        self.assertTrue(supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status))

    def test_is_safe_to_transition_when_unsafe(self) -> None:
        """Test that transition is blocked when safety limits are exceeded."""
        supervisor = SafetySupervisor()
        safety_status = SafetyStatus(failsafe_active=True)
        self.assertFalse(supervisor.is_safe_to_transition(FlightMode.FIXED_WING, safety_status))


class TestDummyPixhawkBridgeSafety(unittest.TestCase):
    """Tests for safety features in DummyPixhawkBridge."""

    def test_initial_state(self) -> None:
        """Test initial state of the bridge."""
        bridge = DummyPixhawkBridge()
        self.assertEqual(bridge.current_mode, FlightMode.MULTICOPTER)
        self.assertEqual(bridge.telemetry.altitude, 10.0)
        self.assertFalse(bridge.safety_status.failsafe_active)

    def test_set_mode_success(self) -> None:
        """Test successful mode change."""
        bridge = DummyPixhawkBridge()
        success = bridge.set_mode(FlightMode.FIXED_WING)
        self.assertTrue(success)
        self.assertEqual(bridge.current_mode, FlightMode.FIXED_WING)

    def test_set_mode_blocked_by_safety(self) -> None:
        """Test that mode change is blocked when safety limits are exceeded."""
        bridge = DummyPixhawkBridge()
        # Manually set telemetry to exceed limits
        bridge.telemetry.airspeed = 25.0  # Exceeds max_airspeed of 20.0
        bridge._check_safety()
        self.assertTrue(bridge.safety_status.failsafe_active)

        # Try to change mode
        success = bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False

    def test_safety_status_update(self) -> None:
        """Test that safety status is updated correctly."""
        bridge = DummyPixhawkBridge()
        bridge.telemetry.airspeed = 25.0  # Exceeds max_airspeed of 20.0
        bridge._check_safety()
        self.assertTrue(bridge.safety_status.airspeed_limit_exceeded)
        self.assertTrue(bridge.safety_status.failsafe_active)


if __name__ == "__main__":
    unittest.main()

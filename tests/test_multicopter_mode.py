import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class TestMulticopterMode:
    """Tests for Multicopter Mode (VTOL Hover) control."""

    def setup_method(self) -> None:
        """Set up a fresh bridge instance for each test."""
        self.bridge = DummyPixhawkBridge(num_rotors=8)
        # Ensure we start in MULTICOPTER mode
        self.bridge.set_mode(FlightMode.MULTICOPTER)

    def test_multicopter_mode_initial_state(self) -> None:
        """Test that the initial mode is MULTICOPTER and states are correct."""
        assert self.bridge.current_mode == FlightMode.MULTICOPTER

        telemetry = self.bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        # Check rotor states
        for rotor in self.bridge.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.phase == 1.0

    def test_multicopter_mode_set_mode(self) -> None:
        """Test setting the mode to MULTICOPTER explicitly."""
        # Start in a different mode
        # First, satisfy FIXED_WING entry conditions
        self.bridge._telemetry_override = True
        self.bridge.telemetry = self.bridge.telemetry.model_copy(
            update={"airspeed": 20.0, "altitude": 50.0}
        )
        self.bridge.set_mode(FlightMode.FIXED_WING)
        assert self.bridge.current_mode == FlightMode.FIXED_WING

        # Now switch back to multicopter
        success = self.bridge.set_mode(FlightMode.MULTICOPTER)
        assert success is True
        assert self.bridge.current_mode == FlightMode.MULTICOPTER  # type: ignore[comparison-overlap]

        telemetry = self.bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        # Verify rotor states
        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.phase == 1.0

    def test_multicopter_throttle_response(self) -> None:
        """Test that thrust responds to throttle in multicopter mode."""
        self.bridge.set_control_intents(throttle=0.5)
        self.bridge._update_multicopter_states()

        # Collective lift should be 0.5 / 8 = 0.0625
        expected_collective = 0.5 / 8

        for i, rotor in enumerate(self.bridge.rotor_states):
            if i in (0, 1, 6, 7):  # Outer group
                # Should have collective + intents (which are 0)
                assert rotor.thrust == pytest.approx(expected_collective)
            else:  # Inner group
                assert rotor.thrust == pytest.approx(expected_collective)

    def test_multicopter_roll_pitch_yaw_intent(self) -> None:
        """Test that roll, pitch, and yaw intents affect outer rotors differentially."""
        self.bridge.set_control_intents(throttle=0.8, roll=0.1, pitch=0.05, yaw=0.02)
        self.bridge._update_multicopter_states()

        expected_collective = 0.8 / 8

        # Expected thrusts:
        # Rotor 0 (FL): 0.1 + 0.1 + 0.05 - 0.02 = 0.23
        # Rotor 1 (FR): 0.1 - 0.1 + 0.05 + 0.02 = 0.07
        # Rotor 6 (RL): 0.1 + 0.1 - 0.05 + 0.02 = 0.17
        # Rotor 7 (RR): 0.1 - 0.1 - 0.05 - 0.02 = -0.07 -> 0.0 (clamped)
        expected_thrusts = {
            0: 0.23,
            1: 0.07,
            6: 0.17,
            7: 0.0,
        }

        for i, rotor in enumerate(self.bridge.rotor_states):
            if i in expected_thrusts:
                assert rotor.thrust == pytest.approx(expected_thrusts[i])
            else:  # Inner group
                assert rotor.thrust == pytest.approx(expected_collective)

    def test_multicopter_tilt_angles(self) -> None:
        """Test that all rotors are tilted to 90 degrees in multicopter mode."""
        self.bridge._update_multicopter_states()

        for rotor in self.bridge.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.target_tilt == 90.0
            assert rotor.current_tilt == 90.0

    def test_multicopter_inner_tilt_deg_is_90(self) -> None:
        """Test that inner rotor tilt_deg is exactly 90.0 in MULTICOPTER mode (Phase 7 goal)."""
        self.bridge._update_multicopter_states()

        # Inner rotors are 2, 3, 4, 5
        for rotor in self.bridge.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):
                assert rotor.tilt == 90.0, f"Inner Rotor {rotor.rotor_id} tilt_deg should be 90.0, got {rotor.tilt}"
                assert rotor.current_tilt == 90.0, f"Inner Rotor {rotor.rotor_id} current_tilt should be 90.0, got {rotor.current_tilt}"
                assert rotor.target_tilt == 90.0, f"Inner Rotor {rotor.rotor_id} target_tilt should be 90.0, got {rotor.target_tilt}"

    def test_multicopter_phase_values(self) -> None:
        """Test that all rotors have phase=1.0 (THRUST) in multicopter mode."""
        self.bridge._update_multicopter_states()

        for rotor in self.bridge.rotor_states:
            assert rotor.phase == 1.0

    def test_multicopter_safety_status(self) -> None:
        """Test that safety status is clear in normal multicopter hover."""
        self.bridge._update_multicopter_states()
        self.bridge._check_safety()

        safety = self.bridge.get_safety_status()
        assert safety.failsafe_active is False
        assert safety.airspeed_limit_exceeded is False
        assert safety.altitude_limit_exceeded is False
        assert safety.tilt_mismatch_detected is False

    def test_multicopter_mode_transition_rejection_on_failsafe(self) -> None:
        """Test that mode transition is rejected if failsafe is active."""
        # Simulate a failsafe condition
        self.bridge.safety_status.failsafe_active = True

        # Try to transition to another mode
        success = self.bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False

    def test_multicopter_mode_transition_to_async_tilt(self) -> None:
        """Test transition to ASYNC_TILT_TRANSITION from MULTICOPTER."""
        success = self.bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        assert success is True
        assert self.bridge.current_mode == FlightMode.ASYNC_TILT_TRANSITION

        # After transition, the state machine should be initialized
        assert self.bridge.transition_state == "INNER_TILT_FORWARD"

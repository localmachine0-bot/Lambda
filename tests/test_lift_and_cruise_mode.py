import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class TestLiftAndCruiseMode:
    """Tests for Lift and Cruise Mode."""

    def setup_method(self) -> None:
        """Set up test fixtures."""
        self.bridge = DummyPixhawkBridge(num_rotors=8)

    def test_lift_and_cruise_mode_states(self) -> None:
        """Test that LIFT_AND_CRUISE mode sets correct rotor states.

        Outer rotors (0, 1, 6, 7): Tilt 0.0 degrees (forward thrust)
        Inner rotors (2, 3, 4, 5): Tilt 90.0 degrees (lift)
        """
        self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        assert self.bridge.current_mode == FlightMode.LIFT_AND_CRUISE
        for rotor in self.bridge.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):
                assert rotor.tilt == 0.0
            else:
                assert rotor.tilt == 90.0
            # Default throttle = 1.0 distributed / 4 to active inner lift rotors
            # Default forward_thrust = 0.0 distributed / 4 to outer rotors
            # So outer rotors have 0.0 thrust, inner rotors have 0.25 thrust
            if rotor.rotor_id in (2, 3, 4, 5):
                assert rotor.thrust == pytest.approx(0.25)
            else:
                assert rotor.thrust == pytest.approx(0.0)

    def test_lift_and_cruise_mode_rejection_due_to_safety(self) -> None:
        """Test that LIFT_AND_CRUISE mode is rejected if safety limits are exceeded."""
        # Override telemetry to exceed airspeed limit
        self.bridge._telemetry_override = True
        self.bridge.telemetry = self.bridge.telemetry.model_copy(
            update={"airspeed": 25.0}
        )
        # Trigger safety check to update safety status
        self.bridge._check_safety()
        # Now try to set mode - should fail
        result = self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        assert result is False
        # Mode should not have changed
        assert self.bridge.current_mode == FlightMode.MULTICOPTER

    def test_lift_and_cruise_mode_rejection_due_to_altitude(self) -> None:
        """Test that LIFT_AND_CRUISE mode is rejected if altitude limit is exceeded."""
        # Override telemetry to exceed altitude limit
        self.bridge._telemetry_override = True
        self.bridge.telemetry = self.bridge.telemetry.model_copy(
            update={"altitude": 150.0}
        )
        # Trigger safety check to update safety status
        self.bridge._check_safety()
        # Now try to set mode - should fail
        result = self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        assert result is False
        # Mode should not have changed
        assert self.bridge.current_mode == FlightMode.MULTICOPTER

    def test_lift_and_cruise_mode_telemetry(self) -> None:
        """Test that LIFT_AND_CRUISE mode sets correct telemetry values."""
        self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        self.bridge.step()
        telemetry = self.bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.LIFT_AND_CRUISE
        # Telemetry should be updated to LIFT_AND_CRUISE values
        assert telemetry.airspeed == 5.0
        assert telemetry.altitude == 20.0

    def test_lift_and_cruise_mode_thrust_distribution_with_intents(self) -> None:
        """Test that thrust is correctly distributed based on control intents in LIFT_AND_CRUISE mode."""
        self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        self.bridge.set_control_intents(throttle=0.8, forward_thrust=0.4, roll=0.1, pitch=0.05, yaw=0.02)
        self.bridge._update_lift_and_cruise_states()

        # Inner rotors (lift): collective lift (0.8/4 = 0.2) + differential roll/pitch/yaw
        # Rotor 2 (FL): 0.2 + 0.1 + 0.05 - 0.02 = 0.33
        # Rotor 3 (FR): 0.2 - 0.1 + 0.05 + 0.02 = 0.17
        # Rotor 4 (RL): 0.2 + 0.1 - 0.05 + 0.02 = 0.27
        # Rotor 5 (RR): 0.2 - 0.1 - 0.05 - 0.02 = 0.03
        expected_inner_thrusts = {
            2: 0.33,
            3: 0.17,
            4: 0.27,
            5: 0.03,
        }
        for i, expected_thrust in expected_inner_thrusts.items():
            assert self.bridge.rotor_states[i].thrust == pytest.approx(expected_thrust)

        # Outer rotors (cruise): forward_thrust/4 = 0.4/4 = 0.1 (no attitude intent)
        for i in (0, 1, 6, 7):
            assert self.bridge.rotor_states[i].thrust == pytest.approx(0.1)

    def test_lift_and_cruise_mode_phase_values(self) -> None:
        """Test that all rotors have phase=1.0 (THRUST) in LIFT_AND_CRUISE mode."""
        self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        for rotor in self.bridge.rotor_states:
            assert rotor.phase == 1.0

    def test_lift_and_cruise_mode_tilt_angles(self) -> None:
        """Test that outer rotors are at 0.0 and inner rotors are at 90.0 in LIFT_AND_CRUISE mode."""
        self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        for rotor in self.bridge.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):
                assert rotor.tilt == 0.0
                assert rotor.target_tilt == 0.0
                assert rotor.current_tilt == 0.0
            else:
                assert rotor.tilt == 90.0
                assert rotor.target_tilt == 90.0
                assert rotor.current_tilt == 90.0

    def test_lift_and_cruise_mode_safety_status(self) -> None:
        """Test that safety status is clear in normal LIFT_AND_CRUISE mode."""
        self.bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        self.bridge._check_safety()

        safety = self.bridge.get_safety_status()
        assert safety.failsafe_active is False
        assert safety.airspeed_limit_exceeded is False
        assert safety.altitude_limit_exceeded is False
        # Tilt mismatch should not be detected in LIFT_AND_CRUISE mode
        assert safety.tilt_mismatch_detected is False

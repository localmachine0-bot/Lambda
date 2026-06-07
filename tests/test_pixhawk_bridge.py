import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class TestMulticopterMode:
    """Tests for Multicopter Mode control logic."""

    def test_initial_multicopter_state(self) -> None:
        """Test that initial state is MULTICOPTER with correct tilt and thrust."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        telemetry = bridge.get_telemetry()

        assert telemetry.current_mode == FlightMode.MULTICOPTER
        assert len(telemetry.rotor_states) == 8

        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.current_tilt == 90.0
            assert rotor.target_tilt == 90.0
            assert rotor.thrust == pytest.approx(1.0 / 8)
            assert rotor.phase == 1.0  # THRUST

    def test_set_mode_multicopter(self) -> None:
        """Test setting mode to MULTICOPTER results in correct rotor states."""
        bridge = DummyPixhawkBridge(num_rotors=8)

        # Satisfy FIXED_WING entry conditions first
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)

        # Now set back to multicopter
        success = bridge.set_mode(FlightMode.MULTICOPTER)
        assert success is True

        telemetry = bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.current_tilt == 90.0
            assert rotor.target_tilt == 90.0
            assert rotor.thrust == pytest.approx(1.0 / 8)

    def test_multicopter_hover_thrust_distribution(self) -> None:
        """Test that thrust is evenly distributed in multicopter mode."""
        for num_rotors in [4, 6, 8, 12]:
            bridge = DummyPixhawkBridge(num_rotors=num_rotors)
            bridge.set_mode(FlightMode.MULTICOPTER)
            telemetry = bridge.get_telemetry()

            expected_thrust = 1.0 / num_rotors
            for rotor in telemetry.rotor_states:
                assert rotor.thrust == pytest.approx(expected_thrust)

    def test_multicopter_tilt_angles(self) -> None:
        """Test that all tilt angles are 90 in multicopter mode."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.set_mode(FlightMode.MULTICOPTER)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.current_tilt == 90.0

    def test_multicopter_safety_status(self) -> None:
        """Test that safety status is normal in multicopter mode with default telemetry."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.set_mode(FlightMode.MULTICOPTER)
        safety = bridge.get_safety_status()

        assert safety.failsafe_active is False
        assert safety.airspeed_limit_exceeded is False
        assert safety.altitude_limit_exceeded is False
        assert safety.tilt_mismatch_detected is False


class TestModeTransition:
    """Tests for mode transitions."""

    def test_transition_to_multicopter_from_fixed_wing(self) -> None:
        """Test transitioning from FIXED_WING to MULTICOPTER."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        # Satisfy FIXED_WING entry conditions
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)

        success = bridge.set_mode(FlightMode.MULTICOPTER)
        assert success is True

        telemetry = bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.thrust == pytest.approx(1.0 / 8)

    def test_transition_to_multicopter_from_lift_and_cruise(self) -> None:
        """Test transitioning from LIFT_AND_CRUISE to MULTICOPTER."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.set_mode(FlightMode.LIFT_AND_CRUISE)

        success = bridge.set_mode(FlightMode.MULTICOPTER)
        assert success is True

        telemetry = bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.thrust == pytest.approx(1.0 / 8)

    def test_transition_to_multicopter_from_async_tilt_transition(self) -> None:
        """Test transitioning from ASYNC_TILT_TRANSITION to MULTICOPTER."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)

        success = bridge.set_mode(FlightMode.MULTICOPTER)
        assert success is True

        telemetry = bridge.get_telemetry()
        assert telemetry.current_mode == FlightMode.MULTICOPTER

        for rotor in telemetry.rotor_states:
            assert rotor.tilt == 90.0
            assert rotor.thrust == pytest.approx(1.0 / 8)

    def test_set_mode_failure_due_to_low_airspeed(self) -> None:
        """Test that FIXED_WING mode transition fails if airspeed is too low."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.telemetry.airspeed = 10.0
        bridge.telemetry.altitude = 50.0
        bridge.safety_status.failsafe_active = False

        success = bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False

    def test_set_mode_failure_due_to_low_altitude(self) -> None:
        """Test that FIXED_WING mode transition fails if altitude is too low."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.telemetry.airspeed = 20.0
        bridge.telemetry.altitude = 5.0
        bridge.safety_status.failsafe_active = False

        success = bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False


class TestSafetySupervisor:
    """Tests for Safety Supervisor."""

    def test_tilt_mismatch_not_detected_in_multicopter(self) -> None:
        """Test that tilt mismatch is detected in multicopter mode if tilts differ."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.set_mode(FlightMode.MULTICOPTER)

        # Manually set tilts to be different to simulate a transient state
        bridge.rotor_states[0].current_tilt = 95.0
        bridge.rotor_states[1].current_tilt = 85.0

        # Check safety
        bridge._check_safety()
        safety = bridge.get_safety_status()

        # In MULTICOPTER mode, tilt mismatch should be detected if it exceeds limit (max_tilt_mismatch = 5.0)
        assert safety.tilt_mismatch_detected is True
        assert safety.failsafe_active is True

    def test_tilt_mismatch_not_detected_in_lift_and_cruise(self) -> None:
        """Test that tilt mismatch is not detected in LIFT_AND_CRUISE mode."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge.set_mode(FlightMode.LIFT_AND_CRUISE)

        # LIFT_AND_CRUISE has tilts 0 and 90, which is a large mismatch
        # But it should not be detected as a fault
        bridge._check_safety()
        safety = bridge.get_safety_status()

        assert safety.tilt_mismatch_detected is False
        assert safety.failsafe_active is False


class TestFixedWingOuterTilt:
    """Tests for Fixed-Wing mode outer rotor tilt (Phase 6)."""

    def test_outer_rotors_tilt_is_zero_in_fixed_wing(self) -> None:
        """Test that outer rotors (0, 1, 6, 7) have tilt_deg = 0 in FIXED_WING mode."""
        bridge = DummyPixhawkBridge(num_rotors=8)
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)

        telemetry = bridge.get_telemetry()
        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):
                assert rotor.tilt == 0.0, f"Outer rotor {rotor.rotor_id} tilt should be 0.0, got {rotor.tilt}"
                assert rotor.current_tilt == 0.0, f"Outer rotor {rotor.rotor_id} current_tilt should be 0.0, got {rotor.current_tilt}"
                assert rotor.target_tilt == 0.0, f"Outer rotor {rotor.rotor_id} target_tilt should be 0.0, got {rotor.target_tilt}"

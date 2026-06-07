import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class TestModeEntryRejectionOnTiltMismatch:
    """Tests for rejecting mode entry when tilt mismatch is detected."""

    @pytest.fixture
    def bridge(self) -> DummyPixhawkBridge:
        return DummyPixhawkBridge(num_rotors=8)

    def test_multicopter_to_fixed_wing_rejected_on_tilt_mismatch(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transitioning to FIXED_WING is rejected if tilt mismatch is detected."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        # Simulate tilt mismatch
        bridge.rotor_states[0].current_tilt = 95.0
        bridge.rotor_states[1].current_tilt = 85.0
        bridge._check_safety()

        assert bridge.get_safety_status().tilt_mismatch_detected is True
        assert bridge.get_safety_status().failsafe_active is True

        success = bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False
        assert bridge.current_mode == FlightMode.MULTICOPTER

    def test_multicopter_to_lift_and_cruise_rejected_on_tilt_mismatch(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transitioning to LIFT_AND_CRUISE is rejected if tilt mismatch is detected."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        # Simulate tilt mismatch
        bridge.rotor_states[0].current_tilt = 95.0
        bridge.rotor_states[1].current_tilt = 85.0
        bridge._check_safety()

        assert bridge.get_safety_status().tilt_mismatch_detected is True

        success = bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        assert success is False
        assert bridge.current_mode == FlightMode.MULTICOPTER

    def test_multicopter_to_async_tilt_rejected_on_tilt_mismatch(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transitioning to ASYNC_TILT_TRANSITION is rejected if tilt mismatch is detected."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        # Simulate tilt mismatch
        bridge.rotor_states[0].current_tilt = 95.0
        bridge.rotor_states[1].current_tilt = 85.0
        bridge._check_safety()

        assert bridge.get_safety_status().tilt_mismatch_detected is True

        success = bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        assert success is False
        assert bridge.current_mode == FlightMode.MULTICOPTER


class TestModeEntryRejectionOnFailsafe:
    """Tests for rejecting mode entry when failsafe is active."""

    @pytest.fixture
    def bridge(self) -> DummyPixhawkBridge:
        return DummyPixhawkBridge(num_rotors=8)

    def test_multicopter_to_fixed_wing_rejected_on_failsafe(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transitioning to FIXED_WING is rejected if failsafe is active."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        # Simulate failsafe
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 25.0})
        bridge._check_safety()

        assert bridge.get_safety_status().failsafe_active is True

        success = bridge.set_mode(FlightMode.FIXED_WING)
        assert success is False
        assert bridge.current_mode == FlightMode.MULTICOPTER

    def test_multicopter_to_lift_and_cruise_rejected_on_failsafe(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transitioning to LIFT_AND_CRUISE is rejected if failsafe is active."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        # Simulate failsafe
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"altitude": 150.0})
        bridge._check_safety()

        assert bridge.get_safety_status().failsafe_active is True

        success = bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        assert success is False
        assert bridge.current_mode == FlightMode.MULTICOPTER

    def test_multicopter_to_async_tilt_rejected_on_failsafe(self, bridge: DummyPixhawkBridge) -> None:
        """Test that transitioning to ASYNC_TILT_TRANSITION is rejected if failsafe is active."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        # Simulate failsafe
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 25.0})
        bridge._check_safety()

        assert bridge.get_safety_status().failsafe_active is True

        success = bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        assert success is False
        assert bridge.current_mode == FlightMode.MULTICOPTER

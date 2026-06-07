import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class TestOuterPhaseThrust:
    """Tests to verify that outer rotors (0, 1, 6, 7) have phase=1.0 (THRUST) in relevant modes."""

    @pytest.fixture
    def bridge(self) -> DummyPixhawkBridge:
        """Create a DummyPixhawkBridge instance for testing."""
        return DummyPixhawkBridge(num_rotors=8)

    def test_outer_phase_thrust_in_multicopter(self, bridge: DummyPixhawkBridge) -> None:
        """Test that outer rotors have phase=1.0 (THRUST) in MULTICOPTER mode."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):  # Outer group
                assert rotor.phase == 1.0, f"Outer Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_outer_phase_thrust_in_fixed_wing(self, bridge: DummyPixhawkBridge) -> None:
        """Test that outer rotors have phase=1.0 (THRUST) in FIXED_WING mode."""
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):  # Outer group
                assert rotor.phase == 1.0, f"Outer Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_outer_phase_thrust_in_lift_and_cruise(self, bridge: DummyPixhawkBridge) -> None:
        """Test that outer rotors have phase=1.0 (THRUST) in LIFT_AND_CRUISE mode."""
        bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):  # Outer group
                assert rotor.phase == 1.0, f"Outer Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_outer_phase_thrust_in_async_tilt_transition(self, bridge: DummyPixhawkBridge) -> None:
        """Test that outer rotors have phase=1.0 (THRUST) during ASYNC_TILT_TRANSITION."""
        bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (0, 1, 6, 7):  # Outer group
                assert rotor.phase == 1.0, f"Outer Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_inner_phase_idle_in_fixed_wing(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors (2, 3, 4, 5) have phase=0.0 (IDLE) in FIXED_WING mode."""
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 0.0, f"Inner Rotor {rotor.rotor_id} phase should be 0.0 (IDLE), got {rotor.phase}"


class TestInnerPhaseThrust:
    """Tests to verify that inner rotors (2, 3, 4, 5) have phase=1.0 (THRUST) in relevant modes."""

    @pytest.fixture
    def bridge(self) -> DummyPixhawkBridge:
        """Create a DummyPixhawkBridge instance for testing."""
        return DummyPixhawkBridge(num_rotors=8)

    def test_inner_phase_thrust_in_multicopter(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors have phase=1.0 (THRUST) in MULTICOPTER mode."""
        bridge.set_mode(FlightMode.MULTICOPTER)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_inner_phase_thrust_in_lift_and_cruise(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors have phase=1.0 (THRUST) in LIFT_AND_CRUISE mode."""
        bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_inner_phase_thrust_in_async_tilt_transition(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors have phase=1.0 (THRUST) during ASYNC_TILT_TRANSITION."""
        bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST), got {rotor.phase}"

    def test_inner_phase_idle_in_fixed_wing(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors have phase=0.0 (IDLE) in FIXED_WING mode."""
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)
        telemetry = bridge.get_telemetry()

        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 0.0, f"Inner Rotor {rotor.rotor_id} phase should be 0.0 (IDLE), got {rotor.phase}"

    def test_inner_phase_thrust_in_all_modes_except_fixed_wing(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors have phase=1.0 (THRUST) in all modes except FIXED_WING."""
        modes_with_thrust = [
            FlightMode.MULTICOPTER,
            FlightMode.LIFT_AND_CRUISE,
            FlightMode.ASYNC_TILT_TRANSITION,
        ]

        for mode in modes_with_thrust:
            if mode == FlightMode.ASYNC_TILT_TRANSITION:
                # For transition, we just set the mode
                bridge.set_mode(mode)
            elif mode == FlightMode.FIXED_WING:
                # Skip FIXED_WING as it's the exception
                continue
            else:
                bridge.set_mode(mode)

            telemetry = bridge.get_telemetry()
            for rotor in telemetry.rotor_states:
                if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                    assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST) in {mode.value}, got {rotor.phase}"

    def test_inner_phase_idle_in_fixed_wing_only(self, bridge: DummyPixhawkBridge) -> None:
        """Test that inner rotors have phase=0.0 (IDLE) only in FIXED_WING mode."""
        # Test FIXED_WING
        bridge._telemetry_override = True
        bridge.telemetry = bridge.telemetry.model_copy(update={"airspeed": 15.0, "altitude": 10.0})
        bridge.set_mode(FlightMode.FIXED_WING)
        telemetry = bridge.get_telemetry()
        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 0.0, f"Inner Rotor {rotor.rotor_id} phase should be 0.0 (IDLE) in FIXED_WING, got {rotor.phase}"

        # Test other modes
        bridge.set_mode(FlightMode.MULTICOPTER)
        telemetry = bridge.get_telemetry()
        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST) in MULTICOPTER, got {rotor.phase}"

        bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
        telemetry = bridge.get_telemetry()
        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST) in LIFT_AND_CRUISE, got {rotor.phase}"

        bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
        telemetry = bridge.get_telemetry()
        for rotor in telemetry.rotor_states:
            if rotor.rotor_id in (2, 3, 4, 5):  # Inner group
                assert rotor.phase == 1.0, f"Inner Rotor {rotor.rotor_id} phase should be 1.0 (THRUST) in ASYNC_TILT_TRANSITION, got {rotor.phase}"

import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


@pytest.fixture
def bridge() -> DummyPixhawkBridge:
    """Create a DummyPixhawkBridge instance for testing."""
    return DummyPixhawkBridge(num_rotors=8)


def test_initial_state_is_multicopter(bridge: DummyPixhawkBridge) -> None:
    """Test that the initial state is MULTICOPTER."""
    assert bridge.current_mode == FlightMode.MULTICOPTER
    telemetry = bridge.get_telemetry()
    assert telemetry.current_mode == FlightMode.MULTICOPTER


def test_set_mode_to_async_tilt_transition(bridge: DummyPixhawkBridge) -> None:
    """Test setting the mode to ASYNC_TILT_TRANSITION."""
    assert bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    assert bridge.current_mode == FlightMode.ASYNC_TILT_TRANSITION
    telemetry = bridge.get_telemetry()
    assert telemetry.current_mode == FlightMode.ASYNC_TILT_TRANSITION


def test_async_tilt_transition_rotor_states(bridge: DummyPixhawkBridge) -> None:
    """Test that rotor states are updated correctly for ASYNC_TILT_TRANSITION."""
    bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    telemetry = bridge.get_telemetry()

    # All rotors should have target_tilt of 90.0
    for rotor in telemetry.rotor_states:
        assert rotor.target_tilt == 90.0
        # Initial current_tilt should be 0.0 (from multicopter mode)
        assert rotor.current_tilt == 0.0
        # Thrust should be maintained
        assert rotor.thrust == 1.0 / 8


def test_async_tilt_transition_progress(bridge: DummyPixhawkBridge) -> None:
    """Test that tilt angles progress towards target during ASYNC_TILT_TRANSITION."""
    bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    bridge._test_seed = 42  # Set seed for deterministic behavior

    # Step the simulation multiple times to allow tilt transition
    for _ in range(100):
        bridge.step()

    telemetry = bridge.get_telemetry()

    # After many steps, all rotors should have reached 90.0 degrees
    for rotor in telemetry.rotor_states:
        assert rotor.current_tilt == 90.0
        assert rotor.tilt == 90.0


def test_async_tilt_transition_safety_no_mismatch(bridge: DummyPixhawkBridge) -> None:
    """Test that tilt mismatch is not detected during ASYNC_TILT_TRANSITION."""
    bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    bridge._test_seed = 42

    # Step the simulation a few times to create tilt mismatch
    for _ in range(10):
        bridge.step()

    safety_status = bridge.get_safety_status()
    # Tilt mismatch should not be detected during transition
    assert not safety_status.tilt_mismatch_detected
    # Failsafe should not be active due to tilt mismatch
    assert not safety_status.failsafe_active


def test_async_tilt_transition_to_fixed_wing(bridge: DummyPixhawkBridge) -> None:
    """Test transitioning from ASYNC_TILT_TRANSITION to FIXED_WING."""
    bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    bridge._test_seed = 42

    # Complete the transition
    for _ in range(100):
        bridge.step()

    # Now transition to FIXED_WING
    assert bridge.set_mode(FlightMode.FIXED_WING)
    assert bridge.current_mode == FlightMode.FIXED_WING

    telemetry = bridge.get_telemetry()
    # In FIXED_WING, half rotors should be at 90.0 with thrust, half at 90.0 with 0 thrust
    half_rotors = bridge.num_rotors // 2
    for i, rotor in enumerate(telemetry.rotor_states):
        assert rotor.tilt == 90.0
        if i < half_rotors:
            assert rotor.thrust == 1.0 / half_rotors
        else:
            assert rotor.thrust == 0.0

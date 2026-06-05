import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


@pytest.fixture
def bridge() -> DummyPixhawkBridge:
    return DummyPixhawkBridge(num_rotors=8)


def test_async_tilt_transition_mode(bridge: DummyPixhawkBridge) -> None:
    bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    assert bridge.current_mode == FlightMode.ASYNC_TILT_TRANSITION
    for rotor in bridge.rotor_states:
        assert rotor.target_tilt == 90.0
        # Initial tilt should be 0.0 if starting from multicopter
        assert rotor.current_tilt == 0.0
        assert rotor.thrust == 1.0 / bridge.num_rotors


def test_async_tilt_transition_step(bridge: DummyPixhawkBridge) -> None:
    bridge.set_mode(FlightMode.ASYNC_TILT_TRANSITION)
    # Initial state
    for rotor in bridge.rotor_states:
        assert rotor.current_tilt == 0.0

    # Step once
    bridge.step()
    # After one step, tilts should have started transitioning
    for rotor in bridge.rotor_states:
        assert rotor.current_tilt > 0.0
        assert rotor.current_tilt <= 90.0

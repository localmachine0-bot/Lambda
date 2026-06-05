import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


@pytest.fixture
def bridge() -> DummyPixhawkBridge:
    return DummyPixhawkBridge(num_rotors=8)


def test_fixed_wing_mode(bridge: DummyPixhawkBridge) -> None:
    bridge.set_mode(FlightMode.FIXED_WING)
    assert bridge.current_mode == FlightMode.FIXED_WING
    half_rotors = bridge.num_rotors // 2
    for i, rotor in enumerate(bridge.rotor_states):
        if i < half_rotors:
            assert rotor.tilt == 90.0
            assert rotor.thrust == 1.0 / half_rotors
        else:
            assert rotor.tilt == 90.0
            assert rotor.thrust == 0.0

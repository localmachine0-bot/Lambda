import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


@pytest.fixture
def bridge() -> DummyPixhawkBridge:
    return DummyPixhawkBridge(num_rotors=8)


def test_lift_and_cruise_mode(bridge: DummyPixhawkBridge) -> None:
    bridge.set_mode(FlightMode.LIFT_AND_CRUISE)
    assert bridge.current_mode == FlightMode.LIFT_AND_CRUISE
    half_rotors = bridge.num_rotors // 2
    for i, rotor in enumerate(bridge.rotor_states):
        if i < half_rotors:
            assert rotor.tilt == 90.0
            assert rotor.thrust == 1.0 / half_rotors
        else:
            assert rotor.tilt == 0.0
            assert rotor.thrust == 1.0 / (bridge.num_rotors - half_rotors)

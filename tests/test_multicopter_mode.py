import pytest

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge


@pytest.fixture
def bridge() -> DummyPixhawkBridge:
    return DummyPixhawkBridge(num_rotors=8)


def test_multicopter_mode(bridge: DummyPixhawkBridge) -> None:
    bridge.set_mode(FlightMode.MULTICOPTER)
    assert bridge.current_mode == FlightMode.MULTICOPTER
    for rotor in bridge.rotor_states:
        assert rotor.tilt == 0.0
        assert rotor.thrust == 1.0 / bridge.num_rotors

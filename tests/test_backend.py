import pytest
from fastapi.testclient import TestClient

from backend.app import app, bridge


@pytest.fixture
def client() -> TestClient:
    """Create a test client."""
    return TestClient(app)


def setup_bridge() -> None:
    """Setup bridge for tests."""
    bridge.start()


def teardown_bridge() -> None:
    """Teardown bridge after tests."""
    bridge.stop()


def test_root(client: TestClient) -> None:
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health(client: TestClient) -> None:
    """Test health endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_set_mode(client: TestClient) -> None:
    """Test setting mode."""
    response = client.post("/api/mode", json={"mode": "MULTICOPTER"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "MULTICOPTER"}


def test_set_mode_invalid(client: TestClient) -> None:
    """Test setting invalid mode."""
    response = client.post("/api/mode", json={"mode": "INVALID"})
    assert response.status_code == 200
    assert response.json() == {"error": "Invalid mode"}


def test_get_telemetry(client: TestClient) -> None:
    """Test getting telemetry."""
    response = client.get("/api/telemetry")
    assert response.status_code == 200
    data = response.json()
    assert "current_mode" in data
    assert "rotor_states" in data


def test_get_safety_status(client: TestClient) -> None:
    """Test getting safety status."""
    response = client.get("/api/safety")
    assert response.status_code == 200
    data = response.json()
    assert "failsafe_active" in data
    assert "airspeed_limit_exceeded" in data

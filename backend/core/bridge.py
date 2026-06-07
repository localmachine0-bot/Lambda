from backend.domain.pixhawk_bridge import DummyPixhawkBridge

# Create the single DummyPixhawkBridge instance
bridge: DummyPixhawkBridge = DummyPixhawkBridge()

__all__ = ["bridge"]

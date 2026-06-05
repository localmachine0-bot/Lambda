from typing import Any

from backend.domain.pixhawk_bridge import DummyPixhawkBridge


class RuntimeBridge:
    """
    Central bridge for runtime operations, connecting the application
    with the Pixhawk simulation and managing sessions/tasks.
    """

    def __init__(self) -> None:
        self.pixhawk_bridge = DummyPixhawkBridge()
        self.sessions: dict[str, dict[str, Any]] = {}
        self.tasks: dict[str, dict[str, Any]] = {}
        self.logs: dict[str, list[str]] = {}

    def start(self) -> None:
        """Start the runtime bridge."""
        self.pixhawk_bridge.start()

    def stop(self) -> None:
        """Stop the runtime bridge."""
        self.pixhawk_bridge.stop()

    def get_all_sessions(self) -> list[dict[str, Any]]:
        """Get all sessions."""
        return list(self.sessions.values())

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        """Get a specific session."""
        return self.sessions.get(session_id)

    def get_logs(self, session_id: str) -> list[str]:
        """Get logs for a specific session."""
        return self.logs.get(session_id, [])

    def get_all_tasks(self) -> list[dict[str, Any]]:
        """Get all tasks."""
        return list(self.tasks.values())

    def create_task(self, task_id: str, description: str) -> dict[str, Any]:
        """Create a new task."""
        task = {"task_id": task_id, "description": description}
        self.tasks[task_id] = task
        return task

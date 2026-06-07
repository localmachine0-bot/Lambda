from typing import Any, Dict, List

from fastapi import APIRouter

from backend.core.bridge import bridge

router = APIRouter()


@router.post("/tasks")
def create_task(task_id: str, description: str) -> Dict[str, Any]:
    """Create a new task."""
    return bridge.create_task(task_id, description)


@router.get("/tasks")
def get_all_tasks() -> List[Dict[str, Any]]:
    """Get all tasks."""
    return bridge.get_all_tasks()

from fastapi import APIRouter, HTTPException

router: APIRouter = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("/")
async def create_task(task_id: str, description: str) -> dict[str, str]:
    """
    새로운 작업을 생성합니다.
    """
    # Lazy import to avoid circular dependency
    from backend.app import bridge

    try:
        bridge.create_task(task_id, description)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    return {"status": "created", "task_id": task_id}


@router.get("/")
async def list_tasks() -> list[dict[str, str]]:
    """
    모든 작업 목록을 반환합니다.
    """
    # Lazy import to avoid circular dependency
    from backend.app import bridge

    tasks = bridge.get_all_tasks()
    return tasks

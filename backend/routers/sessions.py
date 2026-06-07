from typing import Any, Dict, List, Optional

from fastapi import APIRouter

from backend.core.bridge import bridge

router = APIRouter()


@router.get("/sessions")
def get_all_sessions() -> List[Dict[str, Any]]:
    """Get all sessions."""
    return bridge.get_all_sessions()


@router.get("/sessions/{session_id}")
def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Get a specific session."""
    return bridge.get_session(session_id)


@router.get("/sessions/{session_id}/logs")
def get_logs(session_id: str) -> List[Dict[str, Any]]:
    """Get logs for a specific session."""
    return bridge.get_logs(session_id)

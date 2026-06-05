import asyncio
import json
from typing import Any, AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

router: APIRouter = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("/")
async def list_sessions() -> list[dict[str, Any]]:
    """
    모든 세션 목록을 반환합니다.
    """
    # Lazy import to avoid circular dependency
    from backend.app import bridge

    sessions = bridge.get_all_sessions()
    return sessions


@router.get("/{session_id}")
async def get_session(session_id: str) -> dict[str, Any]:
    """
    특정 세션의 상세 정보를 반환합니다.
    """
    # Lazy import to avoid circular dependency
    from backend.app import bridge

    session = bridge.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.get("/{session_id}/logs/stream")
async def stream_logs(session_id: str) -> StreamingResponse:
    """
    실시간 로그 스트리밍 엔드포인트 (SSE 또는 WebSocket 대체용)
    현재는 단순 폴링 기반 시뮬레이션을 제공합니다.
    """

    async def generate() -> AsyncIterator[str]:
        # Lazy import to avoid circular dependency
        from backend.app import bridge

        while True:
            logs = bridge.get_logs(session_id)
            yield f"data: {json.dumps({'logs': logs})}\n\n"
            await asyncio.sleep(1)

    return StreamingResponse(generate(), media_type="text/event-stream")

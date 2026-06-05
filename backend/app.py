from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.domain.models import FlightMode
from backend.domain.pixhawk_bridge import DummyPixhawkBridge
from backend.routers import sessions, tasks

# Create the FastAPI app
app: FastAPI = FastAPI(title="Lambda Pixhawk Companion Upper Controller", version="1.0.0")

# CORS 설정 (프론트엔드와의 통신을 위해)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발 단계에서는 모든 출처 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create the single DummyPixhawkBridge instance
bridge: DummyPixhawkBridge = DummyPixhawkBridge()


@asynccontextmanager
async def lifespan(app_instance: FastAPI) -> Any:
    """Manage startup and shutdown events."""
    bridge.start()
    yield
    bridge.stop()


app.router.lifespan_context = lifespan

# Register routers
app.include_router(tasks.router)
app.include_router(sessions.router)

# Expose bridge and app for other modules to import
__all__ = ["app", "bridge"]


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint for health check."""
    return {"status": "ok"}


@app.get("/api/health")
async def api_health() -> dict[str, str]:
    """API health check endpoint."""
    return {"status": "ok"}


@app.post("/api/mode")
async def set_mode(mode: dict[str, str]) -> dict[str, str]:
    """Set the flight mode."""
    mode_str = mode.get("mode")
    if not mode_str:
        return {"error": "Mode not provided"}

    try:
        flight_mode = FlightMode(mode_str)
    except ValueError:
        return {"error": "Invalid mode"}

    success = bridge.set_mode(flight_mode)
    if success:
        return {"status": "ok", "mode": mode_str}
    else:
        return {"error": "Failed to set mode"}


@app.get("/api/telemetry")
async def get_telemetry() -> dict[str, Any]:
    """Get current telemetry data."""
    telemetry = bridge.get_telemetry()
    return telemetry.model_dump()


@app.get("/api/safety")
async def get_safety_status() -> dict[str, Any]:
    """Get current safety status."""
    safety = bridge.get_safety_status()
    return safety.model_dump()

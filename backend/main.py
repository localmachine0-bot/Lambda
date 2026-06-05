from backend.app import app, bridge


@app.on_event("shutdown")
async def shutdown_event() -> None:
    bridge.stop()


@app.get("/api/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}

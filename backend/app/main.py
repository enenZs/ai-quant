"""FastAPI 应用入口。"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.broadcast import hub
from app.api.routes import backtest, logs, settings_route, strategies
from app.config import get_settings
from app.db.session import async_session_factory, init_db
from app.engine import reload_jobs, shutdown_scheduler, start_scheduler
from app.services.strategy_runner import ensure_sample_strategy


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with async_session_factory() as session:
        await ensure_sample_strategy(session)
        await reload_jobs(session)
    start_scheduler()
    yield
    shutdown_scheduler()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(strategies.router)
    app.include_router(settings_route.router)
    app.include_router(logs.router)
    app.include_router(backtest.router)

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await hub.connect(ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            await hub.disconnect(ws)

    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    static = settings.static_dir
    if static is None:
        root = Path(__file__).resolve().parent.parent.parent
        candidate = root / "frontend" / ".output" / "public"
        if candidate.is_dir():
            static = candidate
    if static and Path(static).is_dir():
        app.mount("/", StaticFiles(directory=str(static), html=True), name="static")

    return app


app = create_app()

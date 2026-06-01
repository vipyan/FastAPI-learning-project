from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.core.errors import install_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import install_middlewares
from app.db.session import dispose_engine
from app.features.health.router import router as health_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    configure_logging(settings)

    app = FastAPI(
        title="Perch FastAPI API",
        version="0.1.0",
        lifespan=lifespan,
    )

    install_middlewares(app, settings)
    install_exception_handlers(app)

    app.include_router(health_router)

    @app.get("/")
    async def root() -> dict[str, str]:
        return {"message": "Response from server"}

    app.include_router(v1_router)
    return app


app = create_app()

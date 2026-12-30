"""FastAPI application factory."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import get_settings
from app.core.errors import register_error_handlers
from app.database import engine
from app.deps import DbSession
from app.routers import admin, auth, catalogue, ingest, insights, profile, workspace

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Football IQ API",
        version="0.3.0",
        description=(
            "Player valuation, performance analytics and scouting data. "
            "Valuations returned here are *recorded* values; model estimates are always labelled AI_ESTIMATE."
        ),
        # Interactive docs are handy locally; production keeps the schema but hides the UI.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        allow_credentials=False,  # tokens travel in the Authorization header, never cookies
        max_age=600,
    )
    register_error_handlers(app)

    @app.get("/health", tags=["health"], summary="Liveness and database check")
    def health(db: DbSession) -> dict[str, str]:
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    for router in (auth.router, catalogue.router, profile.router, workspace.router, admin.router, ingest.router, insights.router):
        app.include_router(router)
    return app


app = create_app()

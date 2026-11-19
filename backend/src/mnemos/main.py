"""Application factory.

Phase 0 scope: app creation, configuration validation and a liveness/
readiness-style health endpoint that reports integration *configuration*
status without contacting external services and without leaking secrets.

No product routes exist yet. Future route modules live in ``mnemos.api``
and must go through application services — never direct DB access from
routes or agents (see RULES.md).
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from mnemos import __version__
from mnemos.config import Settings, get_settings

IntegrationStatus = Literal["configured", "not_configured"]


class HealthResponse(BaseModel):
    """Public, non-secret health payload."""

    status: Literal["ok"]
    app: Literal["mnemos-backend"]
    version: str
    environment: str
    integrations: dict[str, IntegrationStatus]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application. Settings are validated here (fail fast)."""
    resolved = settings if settings is not None else get_settings()

    app = FastAPI(
        title="MNEMOS API",
        version=__version__,
        description=(
            "Provenance-aware multi-agent personal knowledge management and memory "
            "system. Phase 0: foundation only — no product endpoints yet."
        ),
        docs_url="/docs" if resolved.app_env != "production" else None,
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.state.settings = resolved

    @app.get("/health", response_model=HealthResponse, tags=["foundation"])
    def health() -> HealthResponse:
        """Liveness plus configuration status. Never includes secret values."""
        return HealthResponse(
            status="ok",
            app="mnemos-backend",
            version=__version__,
            environment=resolved.app_env,
            integrations={
                "supabase": "configured" if resolved.supabase_configured else "not_configured",
                "openrouter": (
                    "configured" if resolved.openrouter_configured else "not_configured"
                ),
            },
        )

    return app


app = create_app()

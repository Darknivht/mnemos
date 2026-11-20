"""Application factory and lifecycle.

Phase 1A scope: configuration validation, structured logging, request
correlation, the common error envelope, /health and the versioned /api/v1
surface. Product features (ingestion, retrieval, agents, chat) are NOT
implemented; see TRACKER.md for the phase plan.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mnemos import __version__
from mnemos.api.errors import register_exception_handlers
from mnemos.api.rate_limit import make_limiter
from mnemos.api.router import api_router
from mnemos.config import Settings, get_settings
from mnemos.contracts.common import HealthResponse
from mnemos.integrations.supabase.auth import TokenVerifier
from mnemos.logging import get_logger, setup_logging
from mnemos.middleware import RequestContextMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application. Settings are validated here (fail fast)."""
    resolved = settings if settings is not None else get_settings()
    setup_logging(resolved.log_level, json_output=resolved.app_env == "production")
    logger = get_logger("mnemos.app")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info("MNEMOS backend starting (env=%s, version=%s)", resolved.app_env, __version__)
        yield
        logger.info("MNEMOS backend shutting down")

    app = FastAPI(
        title="MNEMOS API",
        version=__version__,
        description=(
            "Provenance-aware multi-agent personal knowledge management and memory "
            "system. Phase 1: application foundation — no knowledge-engine endpoints."
        ),
        docs_url="/docs" if resolved.app_env != "production" else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.state.settings = resolved
    app.state.token_verifier = TokenVerifier(resolved)
    app.state.rate_limiter = make_limiter(resolved)
    app.include_router(api_router)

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

    @app.get("/ready", tags=["foundation"])
    def ready() -> dict[str, object]:
        """Readiness: configuration-level check, distinct from liveness.

        Reports whether required integrations are CONFIGURED. It deliberately
        does not make live network calls on every probe (cheap, deterministic);
        live connectivity is verified by the integration suite and the
        deployment checklist, not by a per-request probe.
        """
        supabase_ok = resolved.supabase_configured
        model_ok = resolved.openrouter_configured and bool(resolved.openrouter_model_default)
        return {
            "ready": supabase_ok,  # database is the hard dependency
            "checks": {
                "supabase_configured": supabase_ok,
                "model_configured": model_ok,
            },
            "note": "configuration-level readiness; live connectivity verified separately",
        }

    return app


app = create_app()

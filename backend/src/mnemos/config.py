"""Application configuration.

All configuration comes from environment variables (optionally via a local
`.env` file at the repository root). Validation happens once, at startup:
a misconfigured process must fail fast with a clear message rather than
degrade silently at request time (blueprint NFR-006).

Secrets policy (FR-064, NFR-004):
- Secret values use ``SecretStr`` so they are masked in repr/logs.
- ``supabase_service_key`` and ``openrouter_api_key`` are server-side only
  and must never be serialized into API responses or client bundles.
- Missing optional credentials are allowed in Phase 0: the corresponding
  integrations are simply reported as "not_configured" by /health.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

# Placeholder values shipped in .env.example. They are explicitly NOT real
# credentials; treating them as configured would be a silent failure.
_PLACEHOLDER_MARKERS = ("placeholder", "your-", "changeme", "replace-me", "example")


def _is_placeholder(value: str) -> bool:
    lowered = value.strip().lower()
    return not lowered or any(marker in lowered for marker in _PLACEHOLDER_MARKERS)


class Settings(BaseSettings):
    """Validated application settings. Instantiate via :func:`get_settings`."""

    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application ---
    app_env: Environment = "development"
    log_level: LogLevel = "INFO"
    backend_host: str = "127.0.0.1"
    backend_port: int = Field(default=8000, ge=1, le=65535)
    frontend_url: str = "http://localhost:5173"

    # --- Supabase (server-side) ---
    supabase_url: str = ""
    supabase_anon_key: SecretStr = SecretStr("")
    supabase_service_key: SecretStr = SecretStr("")
    # Legacy HS256 JWT secret (Dashboard -> Settings -> API -> JWT Secret).
    # Current projects use asymmetric signing keys verified via JWKS instead;
    # either is sufficient for token verification (ADR-009).
    supabase_jwt_secret: SecretStr = SecretStr("")

    # --- Model access (server-side only; never exposed to the browser) ---
    # Provider selection (ADR-015): openrouter (approved primary) or google
    # (Google AI Studio, OpenAI-compatible endpoint). Business logic is
    # provider-agnostic; only the adapter resolves this configuration.
    llm_provider: Literal["openrouter", "google"] = "openrouter"

    # --- OpenRouter ---
    openrouter_api_key: SecretStr = SecretStr("")
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    # Model identifiers are configuration, never code constants (FR-065).
    # No model is selected in advance (blueprint TD-11 is DEFERRED).
    openrouter_model_default: str = ""
    openrouter_model_retrieval: str = ""
    openrouter_model_memory: str = ""
    openrouter_model_verification: str = ""
    openrouter_timeout_seconds: float = Field(default=60.0, gt=0)
    openrouter_max_retries: int = Field(default=3, ge=0, le=10)

    # --- Google AI Studio (OpenAI-compatible endpoint) ---
    google_api_key: SecretStr = SecretStr("")
    google_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    google_model_default: str = ""
    google_model_retrieval: str = ""
    google_model_memory: str = ""
    google_model_verification: str = ""
    # Expensive-operation rate limit (asks/uploads) per identity per minute.
    # 0 disables (tests/dev). Single-process in-memory limiter (ADR-015).
    expensive_rate_limit_per_minute: int = Field(default=20, ge=0, le=1000)

    @field_validator("supabase_url")
    @classmethod
    def _validate_supabase_url(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if not value:
            return ""
        # Local Supabase CLI stack uses http://127.0.0.1:54321 (development only).
        if not value.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            raise ValueError(
                "SUPABASE_URL must be https:// (remote) or http://127.0.0.1|localhost "
                "(local CLI stack), or empty to disable"
            )
        # An explicitly provided URL must be a real-looking value, not a
        # placeholder from .env.example. Placeholders fail fast; the
        # anon-key placeholder is tolerated (reported as not_configured).
        if _is_placeholder(value):
            raise ValueError(
                "SUPABASE_URL looks like a placeholder; set a real project URL or leave it empty"
            )
        return value

    @field_validator("frontend_url", "openrouter_base_url", "google_base_url")
    @classmethod
    def _validate_http_url(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        if not value.startswith(("http://", "https://")):
            raise ValueError("URL settings must start with http:// or https://")
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalise_log_level(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    # --- Derived, non-secret status helpers ---

    @property
    def supabase_configured(self) -> bool:
        url_ok = bool(self.supabase_url)
        key_ok = not _is_placeholder(self.supabase_anon_key.get_secret_value())
        return url_ok and key_ok

    @property
    def openrouter_configured(self) -> bool:
        return not _is_placeholder(self.openrouter_api_key.get_secret_value())

    @property
    def google_configured(self) -> bool:
        return not _is_placeholder(self.google_api_key.get_secret_value())

    @property
    def llm_configured(self) -> bool:
        """Whether the SELECTED provider has a usable key."""
        if self.llm_provider == "google":
            return self.google_configured
        return self.openrouter_configured

    @property
    def llm_model_default(self) -> str:
        """Default model id for the SELECTED provider (never a code constant)."""
        if self.llm_provider == "google":
            return self.google_model_default
        return self.openrouter_model_default

    def llm_model_for(self, responsibility: str) -> str:
        """Resolve the model id for a responsibility under the active provider.

        Falls back to the provider default when no override is set. Empty
        result means 'not configured' — the adapter refuses to call.
        """
        if self.llm_provider == "google":
            override = {
                "retrieval": self.google_model_retrieval,
                "memory": self.google_model_memory,
                "verification": self.google_model_verification,
            }.get(responsibility, "")
            return override or self.google_model_default
        override = {
            "retrieval": self.openrouter_model_retrieval,
            "memory": self.openrouter_model_memory,
            "verification": self.openrouter_model_verification,
        }.get(responsibility, "")
        return override or self.openrouter_model_default

    @property
    def cors_allowed_origins(self) -> list[str]:
        """Only the configured frontend origin is allowed (no wildcard)."""
        return [self.frontend_url]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton (validated on first use)."""
    return Settings()

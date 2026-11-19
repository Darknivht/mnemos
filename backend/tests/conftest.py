"""Shared test fixtures.

Tests must never read a developer's real .env file or contact external
services. Settings in tests are always constructed explicitly.
"""

from __future__ import annotations

import pytest

from mnemos.config import Settings


@pytest.fixture
def settings() -> Settings:
    """Deterministic settings with no credentials and no .env file."""
    return Settings(
        _env_file=None,
        app_env="test",
        supabase_url="",
        supabase_anon_key="",
        supabase_service_key="",
        openrouter_api_key="",
        openrouter_model_default="",
    )

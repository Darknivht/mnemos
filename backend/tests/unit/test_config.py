"""Configuration validation tests (Phase 0 foundation).

Traceability: FR-064 (secrets server-side), FR-065 (model id is config),
NFR-004 (no secrets leaked), NFR-006 (explicit failure on misconfiguration).
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from mnemos.config import Settings


def make_settings(**overrides: object) -> Settings:
    base: dict[str, object] = {"_env_file": None}
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


class TestDefaults:
    def test_defaults_are_safe(self) -> None:
        s = make_settings()
        assert s.app_env == "development"
        assert s.supabase_configured is False
        assert s.openrouter_configured is False
        assert s.openrouter_model_default == ""  # TD-11: no model preselected
        assert s.openrouter_max_retries == 3
        assert s.openrouter_timeout_seconds > 0

    def test_cors_is_explicit_origin_not_wildcard(self) -> None:
        s = make_settings()
        assert s.cors_allowed_origins == ["http://localhost:5173"]
        assert "*" not in s.cors_allowed_origins


class TestValidation:
    def test_invalid_environment_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(app_env="staging-ish")

    def test_invalid_port_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(backend_port=70000)

    def test_non_https_supabase_url_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(supabase_url="http://insecure.example.com")

    def test_local_supabase_url_accepted(self) -> None:
        s = make_settings(supabase_url="http://127.0.0.1:54321")
        assert s.supabase_url == "http://127.0.0.1:54321"

    def test_invalid_log_level_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(log_level="LOUD")

    def test_log_level_case_normalised(self) -> None:
        assert make_settings(log_level="debug").log_level == "DEBUG"

    def test_negative_retries_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(openrouter_max_retries=-1)

    def test_zero_timeout_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(openrouter_timeout_seconds=0)


class TestPlaceholderHandling:
    """Placeholder credentials from .env.example must not count as configured."""

    @pytest.mark.parametrize(
        "key",
        ["", "your-openrouter-api-key", "PLACEHOLDER", "replace-me", "  "],
    )
    def test_placeholder_openrouter_key_not_configured(self, key: str) -> None:
        assert make_settings(openrouter_api_key=key).openrouter_configured is False

    def test_placeholder_supabase_url_rejected(self) -> None:
        with pytest.raises(ValidationError):
            make_settings(supabase_url="https://your-project-ref.supabase.co")

    def test_placeholder_anon_key_not_configured(self) -> None:
        s = make_settings(
            supabase_url="https://abcdefgh.supabase.co",
            supabase_anon_key="your-anon-key",
        )
        assert s.supabase_configured is False

    def test_real_looking_values_are_configured(self) -> None:
        s = make_settings(
            supabase_url="https://abcdefgh.supabase.co",
            supabase_anon_key="eyJhbGciOiJIUzI1NiJ9.test.signature",
            openrouter_api_key="sk-or-v1-testvalue",
        )
        assert s.supabase_configured is True
        assert s.openrouter_configured is True


class TestSecretMasking:
    def test_secrets_masked_in_repr(self) -> None:
        s = make_settings(
            openrouter_api_key="sk-or-v1-supersecret",
            supabase_service_key="service-role-supersecret",
        )
        text = repr(s)
        assert "sk-or-v1-supersecret" not in text
        assert "service-role-supersecret" not in text

    def test_model_dump_masks_secrets_by_default(self) -> None:
        s = make_settings(openrouter_api_key="sk-or-v1-supersecret")
        dumped = str(s.model_dump())
        assert "sk-or-v1-supersecret" not in dumped

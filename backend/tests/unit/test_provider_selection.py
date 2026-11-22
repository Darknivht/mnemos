"""Provider selection tests (ADR-015): openrouter | google via config only."""

from __future__ import annotations

import json

import httpx
import pytest

from mnemos.config import Settings
from mnemos.integrations.openrouter import ModelNotConfigured, OpenRouterAdapter


def make_settings(**overrides: object) -> Settings:
    base: dict[str, object] = {"_env_file": None}
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


def ok_body(content: str = '{"claims": []}') -> dict:
    return {
        "model": "served-model",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
    }


class TestProviderSelection:
    def test_default_provider_is_openrouter(self) -> None:
        s = make_settings()
        assert s.llm_provider == "openrouter"

    def test_invalid_provider_rejected(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            make_settings(llm_provider="azure")

    def test_google_configured_flag(self) -> None:
        s = make_settings(llm_provider="google", google_api_key="AIza-test-key")
        assert s.google_configured is True
        assert s.llm_configured is True
        assert s.openrouter_configured is False

    def test_llm_model_default_follows_provider(self) -> None:
        s = make_settings(
            llm_provider="google",
            google_model_default="gemini-2.0-flash",
            openrouter_model_default="openai/gpt-4o-mini",
        )
        assert s.llm_model_default == "gemini-2.0-flash"

    def test_model_for_responsibility_fallback(self) -> None:
        s = make_settings(
            llm_provider="google",
            google_model_default="gemini-2.0-flash",
            google_model_verification="gemini-2.0-flash-verify",
        )
        assert s.llm_model_for("verification") == "gemini-2.0-flash-verify"
        assert s.llm_model_for("retrieval") == "gemini-2.0-flash"

    def test_google_call_uses_google_endpoint_and_key(self) -> None:
        seen: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["url"] = str(request.url)
            seen["auth"] = request.headers.get("authorization")
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json=ok_body())

        settings = make_settings(
            llm_provider="google",
            google_api_key="AIza-test-key",
            google_model_default="gemini-2.0-flash",
        )
        adapter = OpenRouterAdapter(settings, transport=httpx.MockTransport(handler))
        result = adapter.chat([{"role": "user", "content": "hi"}])
        assert seen["url"] == (
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
            "?key=AIza-test-key"
        )
        assert seen["auth"] == "Bearer AIza-test-key"
        assert seen["body"]["model"] == "gemini-2.0-flash"
        assert result.content == '{"claims": []}'

    def test_google_without_model_is_typed_error(self) -> None:
        settings = make_settings(
            llm_provider="google", google_api_key="AIza-test-key", google_model_default=""
        )
        adapter = OpenRouterAdapter(settings)
        with pytest.raises(ModelNotConfigured):
            adapter.chat([{"role": "user", "content": "hi"}])

    def test_google_without_key_is_typed_error(self) -> None:
        settings = make_settings(
            llm_provider="google", google_api_key="", google_model_default="gemini-2.0-flash"
        )
        adapter = OpenRouterAdapter(settings)
        with pytest.raises(ModelNotConfigured):
            adapter.chat([{"role": "user", "content": "hi"}])

    def test_openrouter_path_unchanged(self) -> None:
        seen: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["url"] = str(request.url)
            return httpx.Response(200, json=ok_body())

        settings = make_settings(
            openrouter_api_key="sk-or-v1-test", openrouter_model_default="vendor/model"
        )
        adapter = OpenRouterAdapter(settings, transport=httpx.MockTransport(handler))
        adapter.chat([{"role": "user", "content": "hi"}])
        assert seen["url"] == "https://openrouter.ai/api/v1/chat/completions"

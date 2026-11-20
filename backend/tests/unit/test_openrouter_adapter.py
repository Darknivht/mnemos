"""OpenRouter adapter tests with mocked transport (Phase 3B, FR-064..067).

No network, no cost. Fault injection proves typed errors and bounded retries.
"""

from __future__ import annotations

import json

import httpx
import pytest

from mnemos.config import Settings
from mnemos.integrations.openrouter import (
    InvalidModelOutput,
    ModelNotConfigured,
    ModelTimeout,
    ModelUnavailable,
    OpenRouterAdapter,
    ProviderError,
    RateLimited,
)


def make_settings(**overrides: object) -> Settings:
    base: dict[str, object] = {
        "_env_file": None,
        "openrouter_api_key": "sk-or-v1-test-key",
        "openrouter_model_default": "test/model",
        "openrouter_max_retries": 2,
        "openrouter_timeout_seconds": 5,
    }
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


def ok_body(content: str = '{"claims": []}') -> dict:
    return {
        "model": "test/model-actual",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


def adapter_with(handler, **settings_overrides) -> OpenRouterAdapter:
    return OpenRouterAdapter(
        make_settings(**settings_overrides), transport=httpx.MockTransport(handler)
    )


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("mnemos.integrations.openrouter.time.sleep", lambda _: None)


class TestSuccess:
    def test_parses_content_model_usage(self) -> None:
        adapter = adapter_with(lambda request: httpx.Response(200, json=ok_body("hello")))
        result = adapter.chat([{"role": "user", "content": "hi"}])
        assert result.content == "hello"
        assert result.model_id == "test/model-actual"  # served id recorded
        assert result.usage.total_tokens == 15
        assert result.duration_ms >= 0

    def test_request_carries_model_and_auth(self) -> None:
        seen: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["auth"] = request.headers.get("authorization")
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json=ok_body())

        adapter_with(handler).chat([{"role": "user", "content": "hi"}])
        assert seen["auth"] == "Bearer sk-or-v1-test-key"
        assert seen["body"]["model"] == "test/model"

    def test_json_schema_requested_when_provided(self) -> None:
        seen: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json=ok_body())

        adapter_with(handler).chat(
            [{"role": "user", "content": "hi"}], json_schema={"type": "object"}
        )
        assert seen["body"]["response_format"]["type"] == "json_schema"


class TestConfiguration:
    def test_no_model_configured_is_typed_error(self) -> None:
        adapter = adapter_with(
            lambda r: httpx.Response(200, json=ok_body()), openrouter_model_default=""
        )
        with pytest.raises(ModelNotConfigured):
            adapter.chat([{"role": "user", "content": "hi"}])

    def test_no_api_key_is_typed_error(self) -> None:
        adapter = adapter_with(lambda r: httpx.Response(200, json=ok_body()), openrouter_api_key="")
        with pytest.raises(ModelNotConfigured):
            adapter.chat([{"role": "user", "content": "hi"}])

    def test_override_model_used(self) -> None:
        seen: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json=ok_body())

        adapter_with(handler).chat(
            [{"role": "user", "content": "hi"}], model_override="other/model"
        )
        assert seen["body"]["model"] == "other/model"


class TestFailures:
    def test_timeout_retries_then_typed_error(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            raise httpx.ReadTimeout("timeout", request=request)

        with pytest.raises(ModelTimeout):
            adapter_with(handler).chat([{"role": "user", "content": "hi"}])
        assert calls["n"] == 3  # initial + 2 bounded retries

    def test_rate_limit_retries_then_typed_error(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(429, headers={"retry-after": "0"})

        with pytest.raises(RateLimited):
            adapter_with(handler).chat([{"role": "user", "content": "hi"}])
        assert calls["n"] == 3

    def test_rate_limit_then_success(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(429)
            return httpx.Response(200, json=ok_body("recovered"))

        result = adapter_with(handler).chat([{"role": "user", "content": "hi"}])
        assert result.content == "recovered"

    def test_auth_error_not_retried(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(401)

        with pytest.raises(ProviderError):
            adapter_with(handler).chat([{"role": "user", "content": "hi"}])
        assert calls["n"] == 1

    def test_unknown_model_typed_error(self) -> None:
        with pytest.raises(ModelUnavailable):
            adapter_with(lambda r: httpx.Response(404)).chat([{"role": "user", "content": "hi"}])

    def test_server_error_retried(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(503)

        with pytest.raises(ProviderError):
            adapter_with(handler).chat([{"role": "user", "content": "hi"}])
        assert calls["n"] == 3

    def test_malformed_response_rejected(self) -> None:
        with pytest.raises(InvalidModelOutput):
            adapter_with(lambda r: httpx.Response(200, json={"choices": []})).chat(
                [{"role": "user", "content": "hi"}]
            )

    def test_empty_content_rejected(self) -> None:
        with pytest.raises(InvalidModelOutput):
            adapter_with(lambda r: httpx.Response(200, json=ok_body("   "))).chat(
                [{"role": "user", "content": "hi"}]
            )

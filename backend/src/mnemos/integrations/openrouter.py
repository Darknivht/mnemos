"""OpenRouter adapter (Phase 3B, ADR-004, FR-064..067).

The ONLY code path that calls a language model. Configuration-driven model
ids; typed errors; bounded retries with backoff; usage logging; structured
output validation happens in the calling service against contract models.

No model is hardcoded. If no model is configured, calls fail with a typed
ModelNotConfigured error — never a silent fallback.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from mnemos.config import Settings
from mnemos.errors import DomainError
from mnemos.logging import get_logger

_logger = get_logger("mnemos.openrouter")


class ModelNotConfigured(DomainError):
    status_code = 503
    code = "model_not_configured"


class ModelTimeout(DomainError):
    status_code = 504
    code = "model_timeout"


class RateLimited(DomainError):
    status_code = 429
    code = "rate_limited"


class ProviderError(DomainError):
    status_code = 502
    code = "provider_error"


class InvalidModelOutput(DomainError):
    status_code = 502
    code = "invalid_model_output"


class ModelUnavailable(DomainError):
    status_code = 503
    code = "model_unavailable"


@dataclass(frozen=True)
class GenerationSettings:
    temperature: float = 0.2
    max_tokens: int = 1500

    def as_dict(self) -> dict[str, Any]:
        return {"temperature": self.temperature, "max_tokens": self.max_tokens}


@dataclass
class ModelUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float | None = None


@dataclass
class ModelResult:
    content: str
    model_id: str  # the model actually served (may differ from requested alias)
    usage: ModelUsage = field(default_factory=ModelUsage)
    settings: dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0


class OpenRouterAdapter:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        self._settings = settings
        self._transport = transport  # test injection point

    def _resolve_provider(self) -> tuple[str, str, str]:
        """Return (api_key, base_url, default_model) for the active provider.

        Provider selection is configuration (ADR-015). Both OpenRouter and
        Google AI Studio expose OpenAI-compatible chat-completions APIs, so
        the transport/protocol below is shared; only endpoint/key/model differ.
        """
        s = self._settings
        if s.llm_provider == "google":
            return (
                s.google_api_key.get_secret_value(),
                s.google_base_url,
                s.google_model_default,
            )
        return (
            s.openrouter_api_key.get_secret_value(),
            s.openrouter_base_url,
            s.openrouter_model_default,
        )

    def _model_for(self, override: str | None) -> str:
        _, _, default_model = self._resolve_provider()
        model = (override or default_model).strip()
        if not model:
            raise ModelNotConfigured(
                "No model is configured for the selected provider. Set the provider's "
                "MODEL_DEFAULT (or a specialist override) after model selection; the "
                "application never picks a model itself."
            )
        return model

    def chat(
        self,
        messages: list[dict[str, str]],
        model_override: str | None = None,
        generation: GenerationSettings | None = None,
        json_schema: dict[str, Any] | None = None,
    ) -> ModelResult:
        """One chat-completion call with bounded retries.

        json_schema: when provided, requests structured output via
        response_format (capability must be verified for the chosen model —
        malformed output is rejected by the caller's schema validation).
        """
        api_key, base_url, _ = self._resolve_provider()
        if not api_key or "your-" in api_key:
            raise ModelNotConfigured(
                f"The API key for provider '{self._settings.llm_provider}' is not configured."
            )
        model = self._model_for(model_override)
        gen = generation or GenerationSettings()

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": gen.temperature,
            "max_tokens": gen.max_tokens,
        }
        if json_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "mnemos_output", "strict": True, "schema": json_schema},
            }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-Title": "MNEMOS",
        }
        url = f"{base_url}/chat/completions"
        if self._settings.llm_provider == "google":
            # Google's OpenAI-compatible layer requires the key as a query
            # parameter as well as the Bearer header (verified live 2026-11-22).
            url = f"{url}?key={api_key}"
        max_retries = self._settings.openrouter_max_retries
        timeout = self._settings.openrouter_timeout_seconds
        start = time.perf_counter()
        last_error: Exception | None = None

        for attempt in range(max_retries + 1):
            try:
                with httpx.Client(timeout=timeout, transport=self._transport) as client:
                    response = client.post(url, json=payload, headers=headers)
                if response.status_code == 200:
                    return self._parse(response.json(), model, gen, start)
                if response.status_code == 429:
                    last_error = RateLimited("The model provider rate-limited the request.")
                    retry_after = response.headers.get("retry-after")
                    self._backoff(attempt, retry_after)
                    continue
                if response.status_code in (401, 403):
                    raise ProviderError("Model provider rejected the credentials.")
                if response.status_code == 404:
                    raise ModelUnavailable(f"Model '{model}' is not available.")
                if response.status_code >= 500:
                    last_error = ProviderError("The model provider returned a server error.")
                    self._backoff(attempt, None)
                    continue
                raise ProviderError(
                    f"The model provider rejected the request (HTTP {response.status_code})."
                )
            except httpx.TimeoutException as exc:
                last_error = ModelTimeout("The model call timed out.")
                self._backoff(attempt, None)
                _logger.warning("Model timeout (attempt %d)", attempt + 1)
                del exc
            except httpx.TransportError:
                last_error = ProviderError("Could not reach the model provider.")
                self._backoff(attempt, None)

        if last_error is None:  # pragma: no cover - loop always sets an error
            raise ProviderError("The model call failed.")
        raise last_error

    @staticmethod
    def _backoff(attempt: int, retry_after: str | None) -> None:
        if retry_after:
            try:
                delay = min(float(retry_after), 30.0)
            except ValueError:
                delay = min(2.0**attempt, 30.0)
        else:
            delay = min(2.0**attempt, 30.0)
        time.sleep(delay + random.uniform(0, 0.25))  # noqa: S311 - jitter, not crypto

    def _parse(
        self, body: dict[str, Any], requested_model: str, gen: GenerationSettings, start: float
    ) -> ModelResult:
        try:
            choice = body["choices"][0]
            content = choice["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise KeyError("empty content")
        except (KeyError, IndexError, TypeError) as exc:
            raise InvalidModelOutput("The model returned a malformed response.") from exc
        usage_raw = body.get("usage") or {}
        usage = ModelUsage(
            prompt_tokens=int(usage_raw.get("prompt_tokens", 0)),
            completion_tokens=int(usage_raw.get("completion_tokens", 0)),
            total_tokens=int(usage_raw.get("total_tokens", 0)),
            cost_usd=usage_raw.get("cost"),
        )
        served = str(body.get("model", requested_model))
        duration_ms = int((time.perf_counter() - start) * 1000)
        # FR-062/NFR-003: record identity/settings/usage — never prompt content.
        _logger.info(
            "model call ok",
            extra={"ctx": {"model": served, "usage": usage.__dict__, "duration_ms": duration_ms}},
        )
        return ModelResult(
            content=content,
            model_id=served,
            usage=usage,
            settings=gen.as_dict(),
            duration_ms=duration_ms,
        )

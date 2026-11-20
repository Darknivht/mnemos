"""Rate limiter + readiness + observability endpoint tests (Stage 1)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from mnemos.api.rate_limit import RateLimited, SlidingWindowLimiter
from mnemos.config import Settings
from mnemos.main import create_app


def make_client(**overrides: object) -> TestClient:
    base: dict[str, object] = {"_env_file": None, "app_env": "test"}
    base.update(overrides)
    return TestClient(create_app(Settings(**base)), raise_server_exceptions=False)  # type: ignore[arg-type]


class TestSlidingWindowLimiter:
    def test_allows_up_to_limit(self) -> None:
        limiter = SlidingWindowLimiter(limit=3, window_seconds=60)
        for _ in range(3):
            limiter.check("user-a")

    def test_blocks_over_limit_with_retry_after(self) -> None:
        limiter = SlidingWindowLimiter(limit=2, window_seconds=60)
        limiter.check("user-a")
        limiter.check("user-a")
        with pytest.raises(RateLimited) as exc:
            limiter.check("user-a")
        assert exc.value.retry_after >= 1
        assert exc.value.status_code == 429

    def test_keys_are_isolated(self) -> None:
        limiter = SlidingWindowLimiter(limit=1, window_seconds=60)
        limiter.check("user-a")
        limiter.check("user-b")  # different key: allowed
        with pytest.raises(RateLimited):
            limiter.check("user-a")

    def test_zero_disables(self) -> None:
        limiter = SlidingWindowLimiter(limit=0)
        for _ in range(100):
            limiter.check("user-a")

    def test_window_expiry(self) -> None:
        limiter = SlidingWindowLimiter(limit=1, window_seconds=0.01)
        limiter.check("user-a")
        import time

        time.sleep(0.02)
        limiter.check("user-a")  # window expired: allowed


class TestReadiness:
    def test_ready_false_without_supabase(self) -> None:
        with make_client() as client:
            body = client.get("/ready").json()
        assert body["ready"] is False
        assert body["checks"]["supabase_configured"] is False

    def test_ready_true_when_configured(self) -> None:
        with make_client(
            supabase_url="https://abcdefgh.supabase.co",
            supabase_anon_key="eyJhbGciOiJIUzI1NiJ9.test.signature",
            openrouter_api_key="sk-or-v1-test",
            openrouter_model_default="test/model",
        ) as client:
            body = client.get("/ready").json()
        assert body["ready"] is True
        assert body["checks"]["model_configured"] is True

    def test_health_still_liveness(self) -> None:
        with make_client() as client:
            assert client.get("/health").json()["status"] == "ok"


class TestObservabilityAuth:
    def test_trace_requires_auth(self) -> None:
        with make_client() as client:
            assert client.get("/api/v1/interactions/some-id").status_code == 401

    def test_memory_requires_auth(self) -> None:
        with make_client() as client:
            assert client.get("/api/v1/workspaces/ws/memory").status_code == 401

    def test_usage_requires_auth(self) -> None:
        with make_client() as client:
            assert client.get("/api/v1/workspaces/ws/usage").status_code == 401


class TestRateLimitedEndpoint:
    def test_ask_rate_limit_returns_429_envelope(self) -> None:
        # limit=1: first ask passes auth gate ordering? ask requires auth;
        # unauthenticated requests hit rate limit dependency FIRST (429 after 1).
        with make_client(expensive_rate_limit_per_minute=1) as client:
            first = client.post("/api/v1/workspaces/ws/ask", json={"question": "q"})
            second = client.post("/api/v1/workspaces/ws/ask", json={"question": "q"})
        # First request: rate ok, then auth 401. Second: rate limited 429.
        assert first.status_code == 401
        assert second.status_code == 429
        assert second.json()["error"]["code"] == "rate_limited"
        assert "retry-after" in second.headers

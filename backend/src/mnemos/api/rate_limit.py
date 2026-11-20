"""Practical in-process rate limiting (Stage 1, gap G5, 6B.5).

Sliding-window limiter for expensive operations (model asks, uploads).
Single-process deployment (NFR-008) makes an in-memory limiter proportionate;
no Redis/queue infrastructure is justified at prototype scale. Limits are
configuration; exceeding them returns a typed 429 with Retry-After.

Keyed by authenticated identity when present (Authorization header digest),
falling back to client host. Keys are hashed — raw tokens never stored.
"""

from __future__ import annotations

import hashlib
import time
from collections import deque

from fastapi import Request

from mnemos.config import Settings
from mnemos.errors import DomainError


class RateLimited(DomainError):
    status_code = 429
    code = "rate_limited"

    def __init__(self, retry_after: int) -> None:
        super().__init__("Too many requests. Please slow down and retry shortly.")
        self.retry_after = retry_after


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: float = 60.0) -> None:
        self._limit = limit
        self._window = window_seconds
        self._hits: dict[str, deque[float]] = {}

    def check(self, key: str) -> None:
        if self._limit <= 0:
            return  # 0 disables limiting (tests/dev)
        now = time.monotonic()
        hits = self._hits.setdefault(key, deque())
        while hits and now - hits[0] > self._window:
            hits.popleft()
        if len(hits) >= self._limit:
            retry_after = max(1, int(self._window - (now - hits[0])))
            raise RateLimited(retry_after)
        hits.append(now)
        # Opportunistic cleanup to bound memory.
        if len(self._hits) > 10_000:
            stale = [k for k, v in self._hits.items() if not v or now - v[-1] > self._window]
            for k in stale:
                del self._hits[k]


def _key(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if auth:
        return hashlib.sha256(auth.encode()).hexdigest()[:32]
    client = request.client.host if request.client else "unknown"
    return f"ip:{client}"


def make_limiter(settings: Settings) -> SlidingWindowLimiter:
    return SlidingWindowLimiter(settings.expensive_rate_limit_per_minute)


def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency for expensive endpoints."""
    limiter: SlidingWindowLimiter | None = getattr(request.app.state, "rate_limiter", None)
    if limiter is not None:
        limiter.check(_key(request))

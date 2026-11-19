"""Typed domain errors and their HTTP mapping (FR-067 pattern, NFR-006, RULES §4/§10).

Every failure path returns a stated outcome: a stable machine-readable code
and a safe human-readable message. Stack traces, SQL and provider internals
never reach the client. Services raise these errors; the API layer translates
them into the common error envelope (mnemos.contracts.common).
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for expected, typed application failures."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    """Resource does not exist OR is not visible to the requester.

    Ownership failures deliberately surface as not-found so foreign resource
    existence is never leaked (RULES §10, FR-003).
    """

    status_code = 404
    code = "not_found"


class Unauthorized(DomainError):
    """Missing or invalid authentication."""

    status_code = 401
    code = "unauthorized"


class Forbidden(DomainError):
    """Authenticated but not permitted (used sparingly; prefer NotFound)."""

    status_code = 403
    code = "forbidden"


class Conflict(DomainError):
    """State conflict, e.g. duplicate name within an owner's scope."""

    status_code = 409
    code = "conflict"


class ValidationFailure(DomainError):
    """Semantic input rejection beyond schema validation (reject, don't clamp)."""

    status_code = 422
    code = "validation_error"


class ServiceUnavailable(DomainError):
    """A required upstream (e.g. Supabase) is not configured or unreachable."""

    status_code = 503
    code = "service_unavailable"

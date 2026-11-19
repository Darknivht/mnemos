"""Common contract shapes: error envelope and health.

Error envelope (all non-2xx responses):

    {"error": {"code": "...", "message": "...", "request_id": "...",
               "details": [...]?}}

`code` is stable and machine-readable; `message` is safe for display;
`details` carries field-level validation problems only (never internals).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

IntegrationStatus = Literal["configured", "not_configured"]


class ErrorDetail(BaseModel):
    field: str
    problem: str


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str = "-"
    details: list[ErrorDetail] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class HealthResponse(BaseModel):
    """Public, non-secret health payload."""

    status: Literal["ok"]
    app: Literal["mnemos-backend"]
    version: str
    environment: str
    integrations: dict[str, IntegrationStatus] = Field(default_factory=dict)

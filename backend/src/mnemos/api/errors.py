"""Central exception handling: every failure becomes the common error envelope.

- DomainError subclasses map to their declared status/code.
- RequestValidationError (schema) -> 422 with field-level details.
- HTTPException (framework, e.g. 404 route) -> envelope with a stable code.
- Unexpected exceptions -> 500 with a generic message; the traceback is
  logged server-side only, never returned (NFR-006, RULES §4).
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from mnemos.contracts.common import ErrorBody, ErrorDetail, ErrorEnvelope
from mnemos.errors import DomainError
from mnemos.logging import get_logger

_logger = get_logger("mnemos.errors")

_HTTP_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
    429: "rate_limited",
    503: "service_unavailable",
}


def _request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "-"))


def _envelope(
    status_code: int,
    code: str,
    message: str,
    request_id: str,
    details: list[ErrorDetail] | None = None,
) -> JSONResponse:
    body = ErrorEnvelope(
        error=ErrorBody(code=code, message=message, request_id=request_id, details=details)
    )
    return JSONResponse(status_code=status_code, content=body.model_dump(exclude_none=True))


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        response = _envelope(exc.status_code, exc.code, exc.message, _request_id(request))
        retry_after = getattr(exc, "retry_after", None)
        if retry_after is not None:
            response.headers["Retry-After"] = str(retry_after)
        return response

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            ErrorDetail(
                field=".".join(str(p) for p in err.get("loc", ())),
                problem=str(err.get("msg", "invalid")),
            )
            for err in exc.errors()
        ]
        return _envelope(
            422, "validation_error", "Request validation failed.", _request_id(request), details
        )

    @app.exception_handler(HTTPException)
    async def _http(request: Request, exc: HTTPException) -> JSONResponse:
        code = _HTTP_CODES.get(exc.status_code, "http_error")
        message = str(exc.detail) if exc.status_code < 500 else "Server error."
        return _envelope(exc.status_code, code, message, _request_id(request))

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        _logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _envelope(
            500, "internal_error", "An unexpected error occurred.", _request_id(request)
        )

"""Request middleware: correlation ids and access logging.

Every request gets an X-Request-ID (incoming value accepted only if it is a
safe token; otherwise generated). The id is attached to the response, the
error envelope and every log line for the request. Request bodies and
Authorization headers are never logged (NFR-004, NFR-010).
"""

from __future__ import annotations

import re
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from mnemos.logging import get_logger, request_id_var

_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_logger = get_logger("mnemos.request")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if _SAFE_ID.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        request.state.request_id = request_id
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = request_id
        _logger.info(
            "%s %s -> %s (%.2f ms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={
                "ctx": {
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response

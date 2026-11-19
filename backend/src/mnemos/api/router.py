"""API versioning convention (Phase 1A decision, ADR-007).

Product endpoints are mounted under `/api/v1`. Breaking changes introduce
`/api/v2` while v1 remains available for a documented deprecation window.
`/health` is intentionally unversioned: it is an operational probe, not a
product contract.
"""

from __future__ import annotations

from fastapi import APIRouter

from mnemos.api.v1 import router as v1_router

api_router = APIRouter(prefix="/api")
api_router.include_router(v1_router)

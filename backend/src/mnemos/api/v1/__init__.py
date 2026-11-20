"""v1 API surface.

Phase 1A: meta router only (API identity/capabilities probe).
Phase 1B adds: auth context (`/me`), workspaces.
Later phases add their resource routers here — routes delegate to services,
never to repositories directly (RULES §2).
"""

from __future__ import annotations

from fastapi import APIRouter

from mnemos.api.v1.knowledge import detail_router as sources_router
from mnemos.api.v1.knowledge import router as knowledge_router
from mnemos.api.v1.me import router as me_router
from mnemos.api.v1.meta import router as meta_router
from mnemos.api.v1.workspaces import router as workspaces_router

router = APIRouter(prefix="/v1")
router.include_router(meta_router)
router.include_router(me_router)
router.include_router(workspaces_router)
router.include_router(knowledge_router)
router.include_router(sources_router)

"""Memory API (Phase 4A): corrections, history, conflicts. Owner-gated."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel

from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.contracts.knowledge import RevisionStatus
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.integrations.supabase.client import user_client
from mnemos.services.memory_service import (
    ConflictResolution,
    CorrectionRequest,
    CorrectionResult,
    MemoryService,
)

router = APIRouter(tags=["memory"])


def _service(request: Request, auth: AuthDep, settings: SettingsDep) -> MemoryService:
    client = user_client(settings, auth.access_token)
    return MemoryService(client, KnowledgeRepository(client))


class StatusChange(BaseModel):
    status: RevisionStatus


@router.post("/chunks/{chunk_id}/correction", response_model=CorrectionResult)
def correct_chunk(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    chunk_id: str,
    body: CorrectionRequest,
) -> CorrectionResult:
    if body.chunk_id != chunk_id:
        from mnemos.errors import ValidationFailure

        raise ValidationFailure("chunk_id in body must match the path.")
    return _service(request, auth, settings).correct_chunk(auth.user_id, body)


@router.post("/chunks/{chunk_id}/status", status_code=204)
def set_status(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    chunk_id: str,
    body: StatusChange,
) -> None:
    _service(request, auth, settings).set_status(auth.user_id, chunk_id, body.status)


@router.get("/chunks/{chunk_id}/history")
def chunk_history(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    chunk_id: str,
) -> list[dict[str, Any]]:
    return _service(request, auth, settings).history(auth.user_id, chunk_id)


@router.get("/workspaces/{workspace_id}/conflicts")
def list_conflicts(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
) -> list[dict[str, Any]]:
    return _service(request, auth, settings).list_conflicts(auth.user_id, workspace_id)


@router.post("/conflicts/{conflict_id}/resolution", status_code=204)
def resolve_conflict(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    conflict_id: str,
    body: ConflictResolution,
) -> None:
    if body.conflict_id != conflict_id:
        from mnemos.errors import ValidationFailure

        raise ValidationFailure("conflict_id in body must match the path.")
    _service(request, auth, settings).resolve_conflict(auth.user_id, body)

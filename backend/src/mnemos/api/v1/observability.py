"""Observability & memory read APIs (Stage 1 completion, gaps G1-G4).

Exposes REAL persisted data only: execution traces (interaction + steps),
workspace memory listing (chunks with revision status), revision links and
actual recorded model usage. No fabricated activity.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel

from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.contracts.knowledge import ChunkRecord
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.errors import NotFound
from mnemos.integrations.supabase.client import user_client

router = APIRouter(tags=["observability"])


class TraceResponse(BaseModel):
    interaction: dict[str, Any]
    steps: list[dict[str, Any]]


class MemoryList(BaseModel):
    chunks: list[ChunkRecord]
    revisions: list[dict[str, Any]]


def _repo(request: Request, auth: AuthDep, settings: SettingsDep) -> KnowledgeRepository:
    return KnowledgeRepository(user_client(settings, auth.access_token))


def _require_workspace(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> None:
    client = user_client(settings, auth.access_token)
    workspace = SupabaseWorkspaceRepository(client).get(workspace_id)
    if workspace is None:
        raise NotFound("Workspace not found.")


@router.get("/interactions/{interaction_id}", response_model=TraceResponse)
def get_trace(
    request: Request, auth: AuthDep, settings: SettingsDep, interaction_id: str
) -> TraceResponse:
    """Real execution trace. RLS restricts visibility to the workspace owner."""
    repo = _repo(request, auth, settings)
    interaction = repo.get_interaction(interaction_id)
    if interaction is None:
        raise NotFound("Interaction not found.")
    return TraceResponse(interaction=interaction, steps=repo.list_steps(interaction_id))


@router.get("/workspaces/{workspace_id}/memory", response_model=MemoryList)
def list_memory(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> MemoryList:
    """Current + historical passages with revision status and explicit links."""
    _require_workspace(request, auth, settings, workspace_id)
    repo = _repo(request, auth, settings)
    return MemoryList(
        chunks=repo.list_chunks_for_workspace(workspace_id),
        revisions=repo.list_revisions(workspace_id),
    )


@router.get("/workspaces/{workspace_id}/usage")
def usage_summary(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> dict[str, Any]:
    """Actual recorded model usage (tokens/calls). Cost is NOT invented:
    pricing is not stored, so only measured token counts are returned."""
    _require_workspace(request, auth, settings, workspace_id)
    return _repo(request, auth, settings).usage_summary(workspace_id)

"""Retrieval API (Phase 3A). POST for structured query bodies."""

from __future__ import annotations

from fastapi import APIRouter, Request

from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.contracts.retrieval import RetrievalRequest, RetrievalResponse
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.integrations.supabase.client import user_client
from mnemos.services.retrieval_service import RetrievalService

router = APIRouter(prefix="/workspaces/{workspace_id}/retrieve", tags=["retrieval"])


@router.post("", response_model=RetrievalResponse)
def retrieve(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    body: RetrievalRequest,
) -> RetrievalResponse:
    # Path workspace is authoritative; a mismatched body scope is rejected.
    if body.workspace_id != workspace_id:
        from mnemos.errors import ValidationFailure

        raise ValidationFailure("workspace_id in body must match the path.")
    client = user_client(settings, auth.access_token)
    service = RetrievalService(client, SupabaseWorkspaceRepository(client))
    return service.retrieve(auth.user_id, body)

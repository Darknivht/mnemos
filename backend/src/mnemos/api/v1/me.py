"""Identity routes (Phase 1B): verified user context."""

from __future__ import annotations

from fastapi import APIRouter, Request

from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.contracts.workspace import MeResponse
from mnemos.db.supabase_repositories import SupabaseProfileRepository, SupabaseWorkspaceRepository
from mnemos.integrations.supabase.client import user_client
from mnemos.services.workspace_service import WorkspaceService

router = APIRouter(tags=["identity"])


@router.get("/me", response_model=MeResponse)
def me(request: Request, auth: AuthDep, settings: SettingsDep) -> MeResponse:
    """Return the verified identity and profile. The id comes from the JWT."""
    client = user_client(settings, auth.access_token)
    service = WorkspaceService(
        SupabaseWorkspaceRepository(client), SupabaseProfileRepository(client)
    )
    return service.me(auth)

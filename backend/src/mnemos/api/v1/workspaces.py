"""Workspace routes (Phase 1B). Thin handlers: validate, delegate, return."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status

from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.contracts.workspace import Workspace, WorkspaceCreate, WorkspaceList, WorkspaceUpdate
from mnemos.db.supabase_repositories import (
    SupabaseProfileRepository,
    SupabaseWorkspaceRepository,
)
from mnemos.integrations.supabase.client import user_client
from mnemos.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _service(request: Request, auth: AuthDep, settings: SettingsDep) -> WorkspaceService:
    client = user_client(settings, auth.access_token)
    return WorkspaceService(SupabaseWorkspaceRepository(client), SupabaseProfileRepository(client))


@router.get("", response_model=WorkspaceList)
def list_workspaces(request: Request, auth: AuthDep, settings: SettingsDep) -> WorkspaceList:
    return _service(request, auth, settings).list_workspaces(auth)


@router.post("", response_model=Workspace, status_code=status.HTTP_201_CREATED)
def create_workspace(
    request: Request, auth: AuthDep, settings: SettingsDep, data: WorkspaceCreate
) -> Workspace:
    return _service(request, auth, settings).create_workspace(auth, data)


@router.get("/{workspace_id}", response_model=Workspace)
def get_workspace(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> Workspace:
    return _service(request, auth, settings).get_workspace(auth, workspace_id)


@router.patch("/{workspace_id}", response_model=Workspace)
def update_workspace(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    data: WorkspaceUpdate,
) -> Workspace:
    return _service(request, auth, settings).update_workspace(auth, workspace_id, data)


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> Response:
    _service(request, auth, settings).delete_workspace(auth, workspace_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

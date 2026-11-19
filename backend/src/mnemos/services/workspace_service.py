"""Workspace application service (Phase 1B).

Owns business rules and ownership enforcement on top of RLS (defence in
depth, FR-003): a workspace id that RLS hides is surfaced as NotFound, never
as a permission hint. Routes call this service; the service calls
repositories; nothing else touches the database.
"""

from __future__ import annotations

from mnemos.contracts.workspace import (
    MeResponse,
    Workspace,
    WorkspaceCreate,
    WorkspaceList,
    WorkspaceUpdate,
)
from mnemos.db.repository import ProfileRepository, WorkspaceRepository
from mnemos.errors import NotFound, ValidationFailure
from mnemos.integrations.supabase.auth import AuthContext


class WorkspaceService:
    def __init__(self, workspaces: WorkspaceRepository, profiles: ProfileRepository) -> None:
        self._workspaces = workspaces
        self._profiles = profiles

    def me(self, auth: AuthContext) -> MeResponse:
        return MeResponse(
            user_id=auth.user_id,
            email=auth.email,
            profile=self._profiles.get(auth.user_id),
        )

    def list_workspaces(self, auth: AuthContext) -> WorkspaceList:
        return WorkspaceList(workspaces=self._workspaces.list_for_user())

    def get_workspace(self, auth: AuthContext, workspace_id: str) -> Workspace:
        workspace = self._workspaces.get(workspace_id)
        if workspace is None:
            raise NotFound("Workspace not found.")
        return workspace

    def create_workspace(self, auth: AuthContext, data: WorkspaceCreate) -> Workspace:
        name = data.name.strip()
        if not name:
            raise ValidationFailure("Workspace name must not be blank.")
        return self._workspaces.create(
            auth.user_id, WorkspaceCreate(name=name, description=data.description)
        )

    def update_workspace(
        self, auth: AuthContext, workspace_id: str, data: WorkspaceUpdate
    ) -> Workspace:
        existing = self.get_workspace(auth, workspace_id)
        if existing.owner_id != auth.user_id:
            # Members may read but not modify; hide the distinction.
            raise NotFound("Workspace not found.")
        if data.name is not None and not data.name.strip():
            raise ValidationFailure("Workspace name must not be blank.")
        updated = self._workspaces.update(workspace_id, data)
        if updated is None:
            raise NotFound("Workspace not found.")
        return updated

    def delete_workspace(self, auth: AuthContext, workspace_id: str) -> None:
        existing = self.get_workspace(auth, workspace_id)
        if existing.owner_id != auth.user_id:
            raise NotFound("Workspace not found.")
        if not self._workspaces.delete(workspace_id):
            raise NotFound("Workspace not found.")

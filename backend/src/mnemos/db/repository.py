"""Repository interfaces (Phase 1B, ADR-009).

Repositories are the ONLY database access path. They are constructed with a
user-scoped Supabase client (RLS-enforced) and expose typed operations —
never raw query builders — to services. Agents never see repositories.
"""

from __future__ import annotations

from typing import Protocol

from mnemos.contracts.workspace import Profile, Workspace, WorkspaceCreate, WorkspaceUpdate


class WorkspaceRepository(Protocol):
    def list_for_user(self) -> list[Workspace]: ...
    def get(self, workspace_id: str) -> Workspace | None: ...
    def create(self, owner_id: str, data: WorkspaceCreate) -> Workspace: ...
    def update(self, workspace_id: str, data: WorkspaceUpdate) -> Workspace | None: ...
    def delete(self, workspace_id: str) -> bool: ...


class ProfileRepository(Protocol):
    def get(self, user_id: str) -> Profile | None: ...

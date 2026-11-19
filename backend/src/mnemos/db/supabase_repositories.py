"""Supabase implementations of the repository interfaces (Phase 1B).

All queries go through PostgREST with the user's access token: RLS decides
visibility. Ownership is additionally enforced in services (defence in depth,
FR-003). Errors from PostgREST are translated to typed domain errors here —
never leaked raw to callers.
"""

from __future__ import annotations

from postgrest.exceptions import APIError
from supabase import Client

from mnemos.contracts.workspace import Profile, Workspace, WorkspaceCreate, WorkspaceUpdate
from mnemos.errors import Conflict, DomainError
from mnemos.logging import get_logger

_logger = get_logger("mnemos.db")


def _translate(exc: APIError, context: str) -> DomainError:
    """Map PostgREST errors to typed failures without leaking internals."""
    code = str(exc.code or "")
    if code == "23505":  # unique_violation
        return Conflict("A workspace with that name already exists.")
    _logger.warning("Database error in %s (code=%s)", context, code)
    return DomainError("A database operation failed.")


class SupabaseWorkspaceRepository:
    def __init__(self, client: Client) -> None:
        self._client = client

    def list_for_user(self) -> list[Workspace]:
        try:
            result = (
                self._client.table("workspace")
                .select("*")
                .order("created_at", desc=False)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "workspace.list") from exc
        return [Workspace.model_validate(row) for row in result.data]

    def get(self, workspace_id: str) -> Workspace | None:
        try:
            result = (
                self._client.table("workspace")
                .select("*")
                .eq("id", workspace_id)
                .limit(1)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "workspace.get") from exc
        rows = result.data
        return Workspace.model_validate(rows[0]) if rows else None

    def create(self, owner_id: str, data: WorkspaceCreate) -> Workspace:
        try:
            result = (
                self._client.table("workspace")
                .insert(
                    {
                        "owner_id": owner_id,
                        "name": data.name,
                        "description": data.description,
                    }
                )
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "workspace.create") from exc
        return Workspace.model_validate(result.data[0])

    def update(self, workspace_id: str, data: WorkspaceUpdate) -> Workspace | None:
        changes = data.model_dump(exclude_none=True)
        if not changes:
            return self.get(workspace_id)
        try:
            result = (
                self._client.table("workspace").update(changes).eq("id", workspace_id).execute()
            )
        except APIError as exc:
            raise _translate(exc, "workspace.update") from exc
        rows = result.data
        return Workspace.model_validate(rows[0]) if rows else None

    def delete(self, workspace_id: str) -> bool:
        try:
            result = self._client.table("workspace").delete().eq("id", workspace_id).execute()
        except APIError as exc:
            raise _translate(exc, "workspace.delete") from exc
        return bool(result.data)


class SupabaseProfileRepository:
    def __init__(self, client: Client) -> None:
        self._client = client

    def get(self, user_id: str) -> Profile | None:
        try:
            result = self._client.table("profile").select("*").eq("id", user_id).limit(1).execute()
        except APIError as exc:
            raise _translate(exc, "profile.get") from exc
        rows = result.data
        return Profile.model_validate(rows[0]) if rows else None

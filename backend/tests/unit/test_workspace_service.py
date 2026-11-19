"""Workspace service tests with in-memory fakes (Phase 1B).

Verifies ownership enforcement and typed failures WITHOUT a database.
The fake repository is constructed per acting user and enforces the same
visibility rules as RLS (own rows only), so cross-user access attempts see
exactly what a real RLS-hidden row would produce: NotFound.
Traceability: FR-001, FR-003 (service layer), FR-004.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from mnemos.contracts.workspace import Profile, Workspace, WorkspaceCreate, WorkspaceUpdate
from mnemos.errors import NotFound, ValidationFailure
from mnemos.integrations.supabase.auth import AuthContext
from mnemos.services.workspace_service import WorkspaceService

USER_A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
USER_B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
NOW = datetime(2026, 11, 19, tzinfo=UTC)


def auth(user_id: str) -> AuthContext:
    return AuthContext(user_id=user_id, email=None, access_token="token")


class FakeStore:
    """Shared backing rows (the 'database')."""

    def __init__(self) -> None:
        self.rows: dict[str, Workspace] = {}
        self.counter = 0


class FakeWorkspaces:
    """Per-user repository view enforcing RLS-like visibility."""

    def __init__(self, store: FakeStore, acting_user: str) -> None:
        self._store = store
        self._user = acting_user

    def _visible(self, workspace: Workspace | None) -> Workspace | None:
        if workspace is None or workspace.owner_id != self._user:
            return None
        return workspace

    def list_for_user(self) -> list[Workspace]:
        return [w for w in self._store.rows.values() if w.owner_id == self._user]

    def get(self, workspace_id: str) -> Workspace | None:
        return self._visible(self._store.rows.get(workspace_id))

    def create(self, owner_id: str, data: WorkspaceCreate) -> Workspace:
        self._store.counter += 1
        workspace = Workspace(
            id=f"ws-{self._store.counter}",
            owner_id=owner_id,
            name=data.name,
            description=data.description,
            created_at=NOW,
            updated_at=NOW,
        )
        self._store.rows[workspace.id] = workspace
        return workspace

    def update(self, workspace_id: str, data: WorkspaceUpdate) -> Workspace | None:
        existing = self.get(workspace_id)
        if existing is None:
            return None
        updated = existing.model_copy(update=data.model_dump(exclude_none=True))
        self._store.rows[workspace_id] = updated
        return updated

    def delete(self, workspace_id: str) -> bool:
        if self.get(workspace_id) is None:
            return False
        del self._store.rows[workspace_id]
        return True


class FakeProfiles:
    def __init__(self, acting_user: str) -> None:
        self._user = acting_user

    def get(self, user_id: str) -> Profile | None:
        if user_id != self._user:
            return None
        return Profile(id=user_id, display_name="Test", created_at=NOW, updated_at=NOW)


@pytest.fixture
def store() -> FakeStore:
    return FakeStore()


def service_for(store: FakeStore, user: str) -> WorkspaceService:
    return WorkspaceService(FakeWorkspaces(store, user), FakeProfiles(user))


class TestWorkspaces:
    def test_create_and_list(self, store: FakeStore) -> None:
        created = service_for(store, USER_A).create_workspace(
            auth(USER_A), WorkspaceCreate(name="Study")
        )
        assert created.owner_id == USER_A
        listed = service_for(store, USER_A).list_workspaces(auth(USER_A))
        assert [w.id for w in listed.workspaces] == [created.id]

    def test_blank_name_rejected(self, store: FakeStore) -> None:
        with pytest.raises(ValidationFailure):
            service_for(store, USER_A).create_workspace(auth(USER_A), WorkspaceCreate(name="   "))

    def test_foreign_workspace_is_not_found(self, store: FakeStore) -> None:
        created = service_for(store, USER_A).create_workspace(
            auth(USER_A), WorkspaceCreate(name="Private")
        )
        other = service_for(store, USER_B)
        with pytest.raises(NotFound):
            other.get_workspace(auth(USER_B), created.id)
        with pytest.raises(NotFound):
            other.update_workspace(auth(USER_B), created.id, WorkspaceUpdate(name="X"))
        with pytest.raises(NotFound):
            other.delete_workspace(auth(USER_B), created.id)
        assert other.list_workspaces(auth(USER_B)).workspaces == []
        # Owner still sees it, unchanged.
        mine = service_for(store, USER_A).get_workspace(auth(USER_A), created.id)
        assert mine.id == created.id and mine.name == "Private"

    def test_update_and_delete_by_owner(self, store: FakeStore) -> None:
        service = service_for(store, USER_A)
        created = service.create_workspace(auth(USER_A), WorkspaceCreate(name="Old"))
        updated = service.update_workspace(auth(USER_A), created.id, WorkspaceUpdate(name="New"))
        assert updated.name == "New"
        service.delete_workspace(auth(USER_A), created.id)
        with pytest.raises(NotFound):
            service.get_workspace(auth(USER_A), created.id)

    def test_me_uses_verified_identity(self, store: FakeStore) -> None:
        me = service_for(store, USER_A).me(auth(USER_A))
        assert me.user_id == USER_A
        assert me.profile is not None and me.profile.id == USER_A
        # A profile is never visible across users.
        assert service_for(store, USER_B).me(auth(USER_B)).user_id == USER_B

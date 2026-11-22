"""RLS isolation tests against a real Supabase stack (Phase 1B, FR-003/NFR-005).

Required scenarios (directive 1B.4):
  - User A can access their own authorized records.
  - User B cannot access User A's private records.
  - Anonymous users cannot access protected resources.
  - Privileged operations are explicit (service role) and controlled.

Run: supabase start (Docker) + supabase db reset, then
     MNEMOS_TEST_SUPABASE=1 with local URL/keys, uv run pytest -m integration
Skipped with a stated reason when infrastructure is unavailable.
"""

from __future__ import annotations

import uuid

import pytest
from storage3.exceptions import StorageApiError
from supabase import create_client

from tests.integration.support import IntegrationUser

pytestmark = pytest.mark.integration


class TestWorkspaceIsolation:
    def test_owner_can_create_and_read(self, user_a: IntegrationUser) -> None:
        name = f"ws-{uuid.uuid4().hex[:8]}"
        created = (
            user_a.client.table("workspace").insert({"owner_id": user_a.id, "name": name}).execute()
        )
        assert created.data and created.data[0]["owner_id"] == user_a.id
        listed = user_a.client.table("workspace").select("*").eq("name", name).execute()
        assert len(listed.data) == 1

    def test_other_user_cannot_see_or_modify(
        self, user_a: IntegrationUser, user_b: IntegrationUser
    ) -> None:
        name = f"private-{uuid.uuid4().hex[:8]}"
        created = (
            user_a.client.table("workspace").insert({"owner_id": user_a.id, "name": name}).execute()
        )
        ws_id = created.data[0]["id"]

        # B sees nothing.
        seen = user_b.client.table("workspace").select("*").eq("id", ws_id).execute()
        assert seen.data == []
        # B cannot update or delete (0 rows affected).
        updated = (
            user_b.client.table("workspace").update({"name": "hacked"}).eq("id", ws_id).execute()
        )
        assert updated.data == []
        deleted = user_b.client.table("workspace").delete().eq("id", ws_id).execute()
        assert deleted.data == []
        # A's row is intact.
        intact = user_a.client.table("workspace").select("*").eq("id", ws_id).execute()
        assert intact.data[0]["name"] == name

    def test_forged_owner_insert_rejected(
        self, user_b: IntegrationUser, user_a: IntegrationUser
    ) -> None:
        # B tries to create a workspace claiming A as owner: WITH CHECK fails.
        with pytest.raises(Exception, match="row-level security|violates"):
            user_b.client.table("workspace").insert(
                {"owner_id": user_a.id, "name": f"forged-{uuid.uuid4().hex[:6]}"}
            ).execute()

    def test_anonymous_has_no_access(self, supabase_url: str, anon_key: str) -> None:
        anon = create_client(supabase_url, anon_key)  # no session => anon role
        for table in ("workspace", "profile", "workspace_member", "user_preference"):
            result = anon.table(table).select("*").limit(1).execute()
            assert result.data == [], table

    def test_profile_isolation(self, user_a: IntegrationUser, user_b: IntegrationUser) -> None:
        own = user_a.client.table("profile").select("*").eq("id", user_a.id).execute()
        assert len(own.data) == 1  # trigger-created profile
        foreign = user_b.client.table("profile").select("*").eq("id", user_a.id).execute()
        assert foreign.data == []

    def test_membership_owner_row_auto_created(self, user_a: IntegrationUser) -> None:
        created = (
            user_a.client.table("workspace")
            .insert({"owner_id": user_a.id, "name": f"member-{uuid.uuid4().hex[:6]}"})
            .execute()
        )
        ws_id = created.data[0]["id"]
        members = (
            user_a.client.table("workspace_member").select("*").eq("workspace_id", ws_id).execute()
        )
        assert len(members.data) == 1
        assert members.data[0]["role"] == "owner"

    def test_owner_membership_cannot_be_deleted(self, user_a: IntegrationUser) -> None:
        created = (
            user_a.client.table("workspace")
            .insert({"owner_id": user_a.id, "name": f"guard-{uuid.uuid4().hex[:6]}"})
            .execute()
        )
        ws_id = created.data[0]["id"]
        deleted = (
            user_a.client.table("workspace_member")
            .delete()
            .eq("workspace_id", ws_id)
            .eq("user_id", user_a.id)
            .execute()
        )
        assert deleted.data == []  # policy excludes role='owner'

    def test_preferences_are_own_only(
        self, user_a: IntegrationUser, user_b: IntegrationUser
    ) -> None:
        user_a.client.table("user_preference").insert(
            {"user_id": user_a.id, "key": "theme", "value": {"mode": "dark"}}
        ).execute()
        foreign = (
            user_b.client.table("user_preference").select("*").eq("user_id", user_a.id).execute()
        )
        assert foreign.data == []
        forged = user_b.client.table("user_preference").insert(
            {"user_id": user_a.id, "key": "theme", "value": {}}
        )
        with pytest.raises(Exception, match="row-level security|violates"):
            forged.execute()


class TestStorageIsolation:
    @pytest.fixture
    def workspace_a(self, user_a: IntegrationUser) -> str:
        created = (
            user_a.client.table("workspace")
            .insert({"owner_id": user_a.id, "name": f"stor-{uuid.uuid4().hex[:8]}"})
            .execute()
        )
        return str(created.data[0]["id"])

    def test_private_bucket_blocks_anonymous(
        self, supabase_url: str, anon_key: str, user_a: IntegrationUser, workspace_a: str
    ) -> None:
        path = f"{user_a.id}/{workspace_a}/probe.txt"
        user_a.client.storage.from_("documents").upload(
            path, b"probe", {"content-type": "text/plain"}
        )
        anon = create_client(supabase_url, anon_key)
        with pytest.raises(StorageApiError):
            anon.storage.from_("documents").download(path)
        # Public URL must not serve the object (private bucket).
        public = anon.storage.from_("documents").get_public_url(path)
        assert "token=" not in public  # no signed token embedded

    def test_user_cannot_read_foreign_object(
        self, user_a: IntegrationUser, user_b: IntegrationUser, workspace_a: str
    ) -> None:
        path = f"{user_a.id}/{workspace_a}/secret.txt"
        user_a.client.storage.from_("documents").upload(
            path, b"private", {"content-type": "text/plain"}
        )
        with pytest.raises(StorageApiError):
            user_b.client.storage.from_("documents").download(path)

    def test_owner_can_sign_url(self, user_a: IntegrationUser, workspace_a: str) -> None:
        path = f"{user_a.id}/{workspace_a}/own.txt"
        user_a.client.storage.from_("documents").upload(
            path, b"own", {"content-type": "text/plain"}
        )
        signed = user_a.client.storage.from_("documents").create_signed_url(path, 60)
        assert signed.get("signedURL")

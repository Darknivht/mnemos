"""Knowledge integration tests against a real Supabase stack (Phase 2 gate).

Covers: full ingestion lifecycle with REAL pgvector storage, provenance
resolution (offset reconstruction from DB), idempotency, cross-user denial
on sources/chunks/embeddings, retrieval function scoping.

Run: supabase start + db reset, MNEMOS_TEST_SUPABASE=1 with local keys,
     uv run pytest -m integration
Skips with stated reasons when infrastructure is unavailable.
"""

from __future__ import annotations

import uuid

import pytest

from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.integrations.embeddings import HashEmbedder
from mnemos.services.ingestion_service import IngestionService
from tests.integration.support import IntegrationUser

pytestmark = pytest.mark.integration


def make_service(user: IntegrationUser) -> IngestionService:
    return IngestionService(
        user.client,
        KnowledgeRepository(user.client),
        SupabaseWorkspaceRepository(user.client),
        embedder=HashEmbedder(),  # test-only: avoids torch in DB tests
    )


@pytest.fixture
def workspace_a(user_a: IntegrationUser) -> str:
    created = (
        user_a.client.table("workspace")
        .insert({"owner_id": user_a.id, "name": f"kb-{uuid.uuid4().hex[:8]}"})
        .execute()
    )
    return str(created.data[0]["id"])


class TestIngestionLifecycle:
    def test_text_ingestion_ready_with_provenance(
        self, user_a: IntegrationUser, workspace_a: str
    ) -> None:
        service = make_service(user_a)
        text = "The deadline is Friday.\n\nSubmit via the portal before midnight."
        outcome = service.ingest_document(
            user_a.id, workspace_a, text.encode(), "deadline.txt", "text/plain"
        )
        assert outcome.source.processing_status == "ready"
        assert outcome.chunk_count >= 1

        # Provenance resolution: every chunk resolves to exact offsets (SC-2).
        detail = service.get_detail(user_a.id, outcome.source.id)
        version = detail.versions[0]
        repo = KnowledgeRepository(user_a.client)
        full_text = repo.get_version_text(version.id)
        assert full_text is not None
        for chunk in repo.list_chunks(version.id):
            assert full_text[chunk.start_offset : chunk.end_offset] == chunk.content
            assert chunk.revision_status == "current"

        # Embeddings exist with recorded model identity (FR-017).
        embeddings = (
            user_a.client.table("embedding")
            .select("chunk_id,model_id,dimensions")
            .in_("chunk_id", [c.id for c in repo.list_chunks(version.id)])
            .execute()
        )
        assert len(embeddings.data) == outcome.chunk_count
        assert all(row["dimensions"] == 384 for row in embeddings.data)

    def test_duplicate_idempotent(self, user_a: IntegrationUser, workspace_a: str) -> None:
        service = make_service(user_a)
        data = b"Identical content for idempotency."
        first = service.ingest_document(user_a.id, workspace_a, data, "a.txt", None)
        second = service.ingest_document(user_a.id, workspace_a, data, "b.txt", None)
        assert second.duplicate and second.source.id == first.source.id

    def test_note_lifecycle(self, user_a: IntegrationUser, workspace_a: str) -> None:
        service = make_service(user_a)
        outcome = service.create_note(user_a.id, workspace_a, "Note", "Remember this fact.")
        assert outcome.source.source_type == "note"
        assert outcome.source.processing_status == "ready"
        assert outcome.source.storage_path is None

    def test_empty_pdf_rejected_and_marked_failed(
        self, user_a: IntegrationUser, workspace_a: str
    ) -> None:
        from mnemos.errors import ValidationFailure

        service = make_service(user_a)
        with pytest.raises(ValidationFailure):
            service.ingest_document(user_a.id, workspace_a, b"   ", "empty.txt", "text/plain")
        sources = service.list_sources(user_a.id, workspace_a)
        assert any(s.processing_status == "failed" for s in sources)


class TestKnowledgeIsolation:
    def test_other_user_cannot_see_sources_chunks_embeddings(
        self, user_a: IntegrationUser, user_b: IntegrationUser, workspace_a: str
    ) -> None:
        service = make_service(user_a)
        outcome = service.ingest_document(
            user_a.id, workspace_a, b"Private knowledge.", "private.txt", None
        )
        repo_a = KnowledgeRepository(user_a.client)
        chunk_ids = [
            c.id for c in repo_a.list_chunks(repo_a.list_versions(outcome.source.id)[0].id)
        ]

        # B sees nothing through direct table access (RLS).
        assert (
            user_b.client.table("source").select("*").eq("id", outcome.source.id).execute().data
            == []
        )
        assert user_b.client.table("chunk").select("*").in_("id", chunk_ids).execute().data == []
        assert (
            user_b.client.table("embedding").select("*").in_("chunk_id", chunk_ids).execute().data
            == []
        )
        # B cannot ingest into A's workspace or delete A's source.
        from mnemos.errors import NotFound

        with pytest.raises(NotFound):
            make_service(user_b).ingest_document(user_b.id, workspace_a, b"x", "x.txt", None)
        with pytest.raises(NotFound):
            make_service(user_b).delete_source(user_b.id, outcome.source.id)

    def test_retrieval_functions_scoped(
        self, user_a: IntegrationUser, user_b: IntegrationUser, workspace_a: str
    ) -> None:
        service = make_service(user_a)
        service.ingest_document(
            user_a.id, workspace_a, b"Deadline Friday portal submission.", "d.txt", None
        )
        query_vector = HashEmbedder().embed(["deadline"])[0]
        # A retrieves through the SQL function.
        a_result = user_a.client.rpc(
            "match_chunks",
            {"query_embedding": query_vector, "ws_id": workspace_a, "match_count": 5},
        ).execute()
        assert len(a_result.data) >= 1
        # B calling the same function on A's workspace gets nothing (RLS invoker).
        b_result = user_b.client.rpc(
            "match_chunks",
            {"query_embedding": query_vector, "ws_id": workspace_a, "match_count": 5},
        ).execute()
        assert b_result.data == []
        # Lexical function likewise.
        b_lex = user_b.client.rpc(
            "lexical_chunks",
            {"query_text": "deadline", "ws_id": workspace_a, "match_count": 5},
        ).execute()
        assert b_lex.data == []

    def test_anonymous_denied(self, supabase_url: str, anon_key: str) -> None:
        from supabase import create_client

        anon = create_client(supabase_url, anon_key)
        for table in ("source", "document_version", "chunk", "embedding", "conversation"):
            assert anon.table(table).select("*").limit(1).execute().data == [], table


class TestDeletionLifecycle:
    def test_delete_cascades_everywhere(self, user_a: IntegrationUser, workspace_a: str) -> None:
        service = make_service(user_a)
        outcome = service.ingest_document(
            user_a.id, workspace_a, b"To be deleted.", "del.txt", None
        )
        repo = KnowledgeRepository(user_a.client)
        version_id = repo.list_versions(outcome.source.id)[0].id
        chunk_ids = [c.id for c in repo.list_chunks(version_id)]
        service.delete_source(user_a.id, outcome.source.id)
        assert (
            user_a.client.table("source").select("*").eq("id", outcome.source.id).execute().data
            == []
        )
        assert user_a.client.table("chunk").select("*").in_("id", chunk_ids).execute().data == []
        assert (
            user_a.client.table("embedding").select("*").in_("chunk_id", chunk_ids).execute().data
            == []
        )

"""Ingestion service tests with in-memory fakes (Phase 2B/2C).

Exercises the full lifecycle mechanics — validation, hashing, idempotency,
status transitions, failure handling, ownership — without a database.
Real DB/RLS behaviour is covered by the integration suite.
Uses HashEmbedder (test-only) so no torch load is needed.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from mnemos.contracts.knowledge import ChunkRecord, DocumentVersionRecord, SourceRecord
from mnemos.contracts.workspace import Workspace
from mnemos.errors import NotFound, ValidationFailure
from mnemos.integrations.embeddings import HashEmbedder
from mnemos.services.chunking import ChunkingConfig
from mnemos.services.ingestion_service import IngestionService, sanitize_filename

USER = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
OTHER = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
WS = "ws-1"
NOW = datetime(2026, 11, 20, tzinfo=UTC)


class FakeStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.removed: list[str] = []

    def from_(self, bucket: str) -> FakeStorage:
        return self

    def upload(self, path: str, data: bytes, opts: dict[str, str]) -> None:
        self.objects[path] = data

    def remove(self, paths: list[str]) -> None:
        self.removed.extend(paths)
        for path in paths:
            self.objects.pop(path, None)


class FakeClient:
    def __init__(self) -> None:
        self.storage = FakeStorage()


class FakeKnowledge:
    """In-memory knowledge store enforcing RLS-like visibility per user."""

    def __init__(self) -> None:
        self.sources: dict[str, dict[str, Any]] = {}
        self.versions: dict[str, dict[str, Any]] = {}
        self.chunks: dict[str, dict[str, Any]] = {}
        self.embeddings: dict[str, dict[str, Any]] = {}
        self.acting_user: str = USER

    def _visible_source(self, row: dict[str, Any] | None) -> dict[str, Any] | None:
        if row is None or row["owner_id"] != self.acting_user:
            return None
        return row

    def find_source_by_hash(self, workspace_id: str, content_hash: str) -> SourceRecord | None:
        for row in self.sources.values():
            if (
                row["workspace_id"] == workspace_id
                and row["content_hash"] == content_hash
                and row["owner_id"] == self.acting_user
            ):
                return SourceRecord.model_validate(row)
        return None

    def create_source(self, payload: dict[str, Any]) -> SourceRecord:
        row = {
            "processing_error": None,
            "processing_config": {},
            "created_at": NOW,
            "submitted_at": NOW,
            "updated_at": NOW,
            "original_filename": None,
            "media_type": None,
            "byte_size": None,
            "storage_path": None,
            **payload,
        }
        self.sources[row["id"]] = row
        return SourceRecord.model_validate(row)

    def get_source(self, source_id: str) -> SourceRecord | None:
        row = self._visible_source(self.sources.get(source_id))
        return SourceRecord.model_validate(row) if row else None

    def list_sources(self, workspace_id: str) -> list[SourceRecord]:
        return [
            SourceRecord.model_validate(row)
            for row in self.sources.values()
            if row["workspace_id"] == workspace_id and row["owner_id"] == self.acting_user
        ]

    def update_source(self, source_id: str, changes: dict[str, Any]) -> SourceRecord | None:
        row = self._visible_source(self.sources.get(source_id))
        if row is None:
            return None
        row.update(changes)
        return SourceRecord.model_validate(row)

    def delete_source(self, source_id: str) -> bool:
        row = self._visible_source(self.sources.get(source_id))
        if row is None:
            return False
        del self.sources[source_id]
        version_ids = [v["id"] for v in self.versions.values() if v["source_id"] == source_id]
        for vid in version_ids:
            del self.versions[vid]
            chunk_ids = [c["id"] for c in self.chunks.values() if c["document_version_id"] == vid]
            for cid in chunk_ids:
                del self.chunks[cid]
                self.embeddings.pop(cid, None)
        return True

    def create_version(self, payload: dict[str, Any]) -> DocumentVersionRecord:
        row = {
            "storage_path": None,
            "extraction_meta": {},
            "superseded_by": None,
            "created_at": NOW,
            **payload,
        }
        self.versions[row["id"]] = row
        return DocumentVersionRecord.model_validate(row)

    def list_versions(self, source_id: str) -> list[DocumentVersionRecord]:
        return [
            DocumentVersionRecord.model_validate(v)
            for v in self.versions.values()
            if v["source_id"] == source_id
        ]

    def insert_chunks(self, version_id: str, drafts: list, method: str) -> list[ChunkRecord]:
        records = []
        for draft in drafts:
            row = {
                "id": f"chunk-{version_id}-{draft.ordinal}",
                "document_version_id": version_id,
                "ordinal": draft.ordinal,
                "content": draft.content,
                "content_hash": draft.content_hash,
                "start_offset": draft.start_offset,
                "end_offset": draft.end_offset,
                "page_label": draft.page_label,
                "section_label": draft.section_label,
                "char_length": len(draft.content),
                "capture_ts": NOW,
                "revision_status": "current",
                "superseded_by_chunk": None,
                "chunking_method": method,
            }
            self.chunks[row["id"]] = row
            records.append(ChunkRecord.model_validate(row))
        return records

    def count_chunks(self, source_id: str) -> int:
        version_ids = {v["id"] for v in self.versions.values() if v["source_id"] == source_id}
        return sum(1 for c in self.chunks.values() if c["document_version_id"] in version_ids)

    def insert_embeddings(
        self,
        chunk_ids: list[str],
        vectors: list[list[float]],
        model_id: str,
        model_version: str,
        dimensions: int,
    ) -> None:
        for chunk_id, vector in zip(chunk_ids, vectors, strict=True):
            self.embeddings[chunk_id] = {
                "model_id": model_id,
                "dimensions": dimensions,
                "vector": vector,
            }


class FakeWorkspaces:
    def get(self, workspace_id: str) -> Workspace | None:
        if workspace_id != WS:
            return None
        return Workspace(
            id=WS,
            owner_id=USER,
            name="Test",
            description="",
            created_at=NOW,
            updated_at=NOW,
        )


@pytest.fixture
def store() -> FakeKnowledge:
    return FakeKnowledge()


@pytest.fixture
def client() -> FakeClient:
    return FakeClient()


def make_service(store: FakeKnowledge, client: FakeClient) -> IngestionService:
    return IngestionService(
        client,  # type: ignore[arg-type]
        store,  # type: ignore[arg-type]
        FakeWorkspaces(),  # type: ignore[arg-type]
        embedder=HashEmbedder(),
        chunking=ChunkingConfig(chunk_size=300, overlap=50),
    )


class TestDocumentIngestion:
    def test_text_document_full_lifecycle(self, store: FakeKnowledge, client: FakeClient) -> None:
        service = make_service(store, client)
        content = b"Deadline is Friday.\n\nSubmission via portal."
        outcome = service.ingest_document(USER, WS, content, "notes.txt", "text/plain")
        assert outcome.source.processing_status == "ready"
        assert outcome.chunk_count >= 1
        assert not outcome.duplicate
        # Original preserved in private storage.
        assert len(client.storage.objects) == 1
        stored = next(iter(client.storage.objects.values()))
        assert stored == content
        # Version + chunks + embeddings exist and are traceable.
        versions = store.list_versions(outcome.source.id)
        assert len(versions) == 1
        assert versions[0].content_hash == outcome.source.content_hash
        for chunk in store.chunks.values():
            assert chunk["id"] in store.embeddings
            assert store.embeddings[chunk["id"]]["dimensions"] == 384

    def test_duplicate_submission_idempotent(
        self, store: FakeKnowledge, client: FakeClient
    ) -> None:
        service = make_service(store, client)
        content = b"Same content twice."
        first = service.ingest_document(USER, WS, content, "a.txt", None)
        second = service.ingest_document(USER, WS, content, "b.txt", None)
        assert second.duplicate
        assert second.source.id == first.source.id
        assert len(store.sources) == 1

    def test_empty_file_rejected(self, store: FakeKnowledge, client: FakeClient) -> None:
        with pytest.raises(ValidationFailure, match="empty"):
            make_service(store, client).ingest_document(USER, WS, b"", "x.txt", None)

    def test_oversize_rejected(self, store: FakeKnowledge, client: FakeClient) -> None:
        with pytest.raises(ValidationFailure, match="20 MiB"):
            make_service(store, client).ingest_document(
                USER, WS, b"x" * (20 * 1024 * 1024 + 1), "big.txt", None
            )

    def test_textless_content_marks_failed(self, store: FakeKnowledge, client: FakeClient) -> None:
        service = make_service(store, client)
        with pytest.raises(ValidationFailure):
            service.ingest_document(USER, WS, b"   \n  ", "empty.txt", "text/plain")
        failed = [s for s in store.sources.values() if s["processing_status"] == "failed"]
        assert len(failed) == 1
        assert failed[0]["processing_error"]

    def test_foreign_workspace_denied(self, store: FakeKnowledge, client: FakeClient) -> None:
        with pytest.raises(NotFound):
            make_service(store, client).ingest_document(USER, "ws-other", b"hi", "x.txt", None)

    def test_other_user_cannot_ingest_into_workspace(
        self, store: FakeKnowledge, client: FakeClient
    ) -> None:
        store.acting_user = OTHER
        with pytest.raises(NotFound):
            make_service(store, client).ingest_document(OTHER, WS, b"hi", "x.txt", None)


class TestNotes:
    def test_note_is_a_source(self, store: FakeKnowledge, client: FakeClient) -> None:
        service = make_service(store, client)
        outcome = service.create_note(USER, WS, "My note", "Remember the deadline.")
        assert outcome.source.source_type == "note"
        assert outcome.source.processing_status == "ready"
        assert outcome.source.storage_path is None  # notes have no original file
        assert outcome.chunk_count >= 1

    def test_empty_note_rejected(self, store: FakeKnowledge, client: FakeClient) -> None:
        with pytest.raises(ValidationFailure, match="empty"):
            make_service(store, client).create_note(USER, WS, "Title", "   ")

    def test_duplicate_note_idempotent(self, store: FakeKnowledge, client: FakeClient) -> None:
        service = make_service(store, client)
        first = service.create_note(USER, WS, "A", "Identical body")
        second = service.create_note(USER, WS, "B", "Identical body")
        assert second.duplicate and second.source.id == first.source.id


class TestLifecycle:
    def test_delete_cascades_and_removes_original(
        self, store: FakeKnowledge, client: FakeClient
    ) -> None:
        service = make_service(store, client)
        outcome = service.ingest_document(USER, WS, b"Delete me.", "d.txt", None)
        service.delete_source(USER, outcome.source.id)
        assert store.sources == {}
        assert store.versions == {}
        assert store.chunks == {}
        assert store.embeddings == {}
        assert client.storage.objects == {}

    def test_other_user_cannot_delete(self, store: FakeKnowledge, client: FakeClient) -> None:
        service = make_service(store, client)
        outcome = service.ingest_document(USER, WS, b"Private.", "p.txt", None)
        store.acting_user = OTHER
        with pytest.raises(NotFound):
            service.delete_source(OTHER, outcome.source.id)
        assert outcome.source.id in store.sources

    def test_detail_includes_versions_and_count(
        self, store: FakeKnowledge, client: FakeClient
    ) -> None:
        service = make_service(store, client)
        outcome = service.ingest_document(USER, WS, b"Detail content.", "d.txt", None)
        detail = service.get_detail(USER, outcome.source.id)
        assert len(detail.versions) == 1
        assert detail.chunk_count == outcome.chunk_count


class TestFilenameSafety:
    def test_path_traversal_stripped(self) -> None:
        assert sanitize_filename("../../etc/passwd") == "passwd"
        assert sanitize_filename("..\\..\\secret.txt") == "secret.txt"

    def test_unsafe_characters_replaced(self) -> None:
        assert sanitize_filename("a<b>c:d.txt") == "a_b_c_d.txt"

    def test_empty_falls_back(self) -> None:
        assert sanitize_filename("...") == "upload"

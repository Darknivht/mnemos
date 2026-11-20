"""Memory service tests (Phase 4A): corrections, transitions, history,
conflict resolution, ownership. In-memory fakes; no database."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from mnemos.contracts.knowledge import ChunkRecord, SourceRecord
from mnemos.errors import Conflict, NotFound, ValidationFailure
from mnemos.integrations.embeddings import HashEmbedder
from mnemos.services.memory_service import (
    ConflictResolution,
    CorrectionRequest,
    MemoryService,
)

NOW = datetime(2026, 11, 20, tzinfo=UTC)
USER = "user-a"
OTHER = "user-b"
WS = "ws-1"


class FakeKnowledge:
    def __init__(self) -> None:
        self.chunks: dict[str, dict[str, Any]] = {}
        self.sources: dict[str, dict[str, Any]] = {}
        self.versions: list[dict[str, Any]] = []
        self.embeddings: dict[str, Any] = {}
        self.counter = 0

    def add_chunk(
        self, chunk_id: str, content: str, status: str = "current", owner: str = USER
    ) -> None:
        source_id = f"src-{chunk_id}"
        self.sources[source_id] = {"id": source_id, "owner_id": owner, "workspace_id": WS}
        self.chunks[chunk_id] = {
            "id": chunk_id,
            "document_version_id": f"v-{chunk_id}",
            "ordinal": 0,
            "content": content,
            "content_hash": "h",
            "start_offset": 0,
            "end_offset": len(content),
            "char_length": len(content),
            "capture_ts": NOW,
            "revision_status": status,
            "superseded_by_chunk": None,
            "chunking_method": "test",
            "page_label": None,
            "section_label": None,
        }
        self.versions.append(
            {
                "id": f"v-{chunk_id}",
                "source_id": source_id,
                "version_number": 1,
                "content_hash": "h",
                "created_at": NOW,
                "superseded_by": None,
                "storage_path": None,
                "extraction_meta": {},
            }
        )

    def get_chunk(self, chunk_id: str) -> ChunkRecord | None:
        row = self.chunks.get(chunk_id)
        return ChunkRecord.model_validate(row) if row else None

    def chunk_scope(self, chunk_id: str) -> tuple[str, str] | None:
        if chunk_id not in self.chunks:
            return None
        return f"src-{chunk_id}", WS

    def get_source(self, source_id: str) -> SourceRecord | None:
        row = self.sources.get(source_id)
        if row is None:
            return None
        return SourceRecord(
            id=row["id"],
            workspace_id=WS,
            owner_id=row["owner_id"],
            source_type="note",
            title="t",
            processing_status="ready",
            created_at=NOW,
            submitted_at=NOW,
            updated_at=NOW,
        )

    def list_versions(self, source_id: str):
        from mnemos.contracts.knowledge import DocumentVersionRecord

        return [
            DocumentVersionRecord.model_validate(v)
            for v in self.versions
            if v["source_id"] == source_id
        ]

    def create_version(self, payload: dict[str, Any]):
        from mnemos.contracts.knowledge import DocumentVersionRecord

        row = {
            "storage_path": None,
            "extraction_meta": {},
            "superseded_by": None,
            "created_at": NOW,
            **payload,
        }
        self.versions.append(row)
        return DocumentVersionRecord.model_validate(row)

    def insert_chunks(self, version_id: str, drafts: list, method: str):
        records = []
        for draft in drafts:
            self.counter += 1
            chunk_id = f"new-{self.counter}"
            self.chunks[chunk_id] = {
                "id": chunk_id,
                "document_version_id": version_id,
                "ordinal": draft.ordinal,
                "content": draft.content,
                "content_hash": draft.content_hash,
                "start_offset": draft.start_offset,
                "end_offset": draft.end_offset,
                "char_length": len(draft.content),
                "capture_ts": NOW,
                "revision_status": "current",
                "superseded_by_chunk": None,
                "chunking_method": method,
                "page_label": None,
                "section_label": None,
            }
            records.append(ChunkRecord.model_validate(self.chunks[chunk_id]))
        return records

    def insert_embeddings(self, chunk_ids, vectors, model_id, model_version, dimensions):
        for cid, vec in zip(chunk_ids, vectors, strict=True):
            self.embeddings[cid] = vec

    def update_chunk_status(
        self, chunk_id: str, status: str, successor_id: str | None = None
    ) -> None:
        self.chunks[chunk_id]["revision_status"] = status
        if successor_id:
            self.chunks[chunk_id]["superseded_by_chunk"] = successor_id


class FakeTable:
    def __init__(self, client: FakeClient, name: str) -> None:
        self._client = client
        self._name = name
        self._filters: dict[str, Any] = {}
        self._payload: Any = None
        self._op = "select"

    def insert(self, payload: Any) -> FakeTable:
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload: Any) -> FakeTable:
        self._op = "update"
        self._payload = payload
        return self

    def select(self, *_: Any) -> FakeTable:
        return self

    def eq(self, key: str, value: Any) -> FakeTable:
        self._filters[key] = value
        return self

    def or_(self, *_: Any) -> FakeTable:
        return self

    def order(self, *_: Any) -> FakeTable:
        return self

    def limit(self, *_: Any) -> FakeTable:
        return self

    def execute(self) -> Any:
        store = self._client.tables.setdefault(self._name, [])
        if self._op == "insert":
            rows = self._payload if isinstance(self._payload, list) else [self._payload]
            store.extend(rows)
            return type("R", (), {"data": rows})()
        if self._op == "update":
            matched = [r for r in store if all(r.get(k) == v for k, v in self._filters.items())]
            for row in matched:
                row.update(self._payload)
            return type("R", (), {"data": matched})()
        matched = [r for r in store if all(r.get(k) == v for k, v in self._filters.items())]
        return type("R", (), {"data": matched})()


class FakeClient:
    def __init__(self) -> None:
        self.tables: dict[str, list[dict[str, Any]]] = {}

    def table(self, name: str) -> FakeTable:
        return FakeTable(self, name)


@pytest.fixture
def knowledge() -> FakeKnowledge:
    store = FakeKnowledge()
    store.add_chunk("c1", "The deadline is 5 December.")
    return store


@pytest.fixture
def client() -> FakeClient:
    return FakeClient()


def make_service(knowledge: FakeKnowledge, client: FakeClient) -> MemoryService:
    return MemoryService(client, knowledge, embedder=HashEmbedder())  # type: ignore[arg-type]


class TestCorrections:
    def test_correction_preserves_old_and_links(self, knowledge, client) -> None:
        service = make_service(knowledge, client)
        result = service.correct_chunk(
            USER,
            CorrectionRequest(
                chunk_id="c1",
                corrected_text="The deadline is 12 December.",
                reason="Schedule changed",
            ),
        )
        old = knowledge.chunks["c1"]
        assert old["revision_status"] == "superseded"
        assert old["superseded_by_chunk"] == result.new_chunk_id
        assert old["content"] == "The deadline is 5 December."  # preserved
        new = knowledge.chunks[result.new_chunk_id]
        assert new["revision_status"] == "current"
        assert "12 December" in new["content"]
        assert result.new_chunk_id in knowledge.embeddings
        links = client.tables["revision_link"]
        assert links[0]["relation"] == "corrects"
        assert links[0]["origin"] == "user_correction"

    def test_correction_creates_new_version(self, knowledge, client) -> None:
        service = make_service(knowledge, client)
        result = service.correct_chunk(
            USER, CorrectionRequest(chunk_id="c1", corrected_text="New fact.")
        )
        versions = knowledge.list_versions("src-c1")
        assert any(v.id == result.new_version_id and v.version_number == 2 for v in versions)

    def test_superseded_chunk_cannot_be_corrected_again(self, knowledge, client) -> None:
        service = make_service(knowledge, client)
        service.correct_chunk(USER, CorrectionRequest(chunk_id="c1", corrected_text="v2"))
        with pytest.raises(Conflict):
            service.correct_chunk(USER, CorrectionRequest(chunk_id="c1", corrected_text="v3"))

    def test_other_user_cannot_correct(self, knowledge, client) -> None:
        with pytest.raises(NotFound):
            make_service(knowledge, client).correct_chunk(
                OTHER, CorrectionRequest(chunk_id="c1", corrected_text="hacked")
            )

    def test_missing_chunk_not_found(self, knowledge, client) -> None:
        with pytest.raises(NotFound):
            make_service(knowledge, client).correct_chunk(
                USER, CorrectionRequest(chunk_id="ghost", corrected_text="x")
            )

    def test_empty_correction_rejected(self, knowledge, client) -> None:
        with pytest.raises(ValidationFailure):
            make_service(knowledge, client).correct_chunk(
                USER, CorrectionRequest(chunk_id="c1", corrected_text="   ")
            )


class TestStatusTransitions:
    def test_current_to_old_allowed(self, knowledge, client) -> None:
        make_service(knowledge, client).set_status(USER, "c1", "old")
        assert knowledge.chunks["c1"]["revision_status"] == "old"

    def test_superseded_is_terminal(self, knowledge, client) -> None:
        knowledge.chunks["c1"]["revision_status"] = "superseded"
        knowledge.chunks["c1"]["superseded_by_chunk"] = "x"
        with pytest.raises(ValidationFailure):
            make_service(knowledge, client).set_status(USER, "c1", "current")

    def test_supersession_requires_correction_workflow(self, knowledge, client) -> None:
        with pytest.raises(ValidationFailure, match="successor"):
            make_service(knowledge, client).set_status(USER, "c1", "superseded")

    def test_invalid_transition_rejected(self, knowledge, client) -> None:
        knowledge.chunks["c1"]["revision_status"] = "old"
        with pytest.raises(ValidationFailure):
            make_service(knowledge, client).set_status(USER, "c1", "disputed")


class TestHistory:
    def test_history_includes_successor(self, knowledge, client) -> None:
        service = make_service(knowledge, client)
        result = service.correct_chunk(
            USER, CorrectionRequest(chunk_id="c1", corrected_text="Updated fact.")
        )
        chain = service.history(USER, "c1")
        ids = [entry["chunk"]["id"] for entry in chain]
        assert "c1" in ids and result.new_chunk_id in ids
        assert chain[0]["links"]

    def test_history_foreign_denied(self, knowledge, client) -> None:
        with pytest.raises(NotFound):
            make_service(knowledge, client).history(OTHER, "c1")


class TestConflicts:
    def test_user_resolution_recorded(self, knowledge, client) -> None:
        client.tables["conflict"] = [{"id": "cf1", "workspace_id": WS, "status": "unresolved"}]
        service = make_service(knowledge, client)
        service.resolve_conflict(
            USER, ConflictResolution(conflict_id="cf1", decision="resolved", note="Checked")
        )
        row = client.tables["conflict"][0]
        assert row["status"] == "resolved"
        assert row["resolved_by"] == USER

    def test_double_resolution_rejected(self, knowledge, client) -> None:
        client.tables["conflict"] = [{"id": "cf1", "workspace_id": WS, "status": "resolved"}]
        with pytest.raises(Conflict):
            make_service(knowledge, client).resolve_conflict(
                USER, ConflictResolution(conflict_id="cf1", decision="dismissed")
            )

    def test_missing_conflict_not_found(self, knowledge, client) -> None:
        with pytest.raises(NotFound):
            make_service(knowledge, client).resolve_conflict(
                USER, ConflictResolution(conflict_id="ghost", decision="resolved")
            )

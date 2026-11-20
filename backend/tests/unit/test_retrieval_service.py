"""Retrieval service tests with a fake RPC client (Phase 3A).

Verifies fusion math, floor behaviour, bounds, scoping and evidence contract
without a database. Real pgvector/FTS behaviour: integration suite.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from mnemos.contracts.retrieval import MAX_PASSAGES, RetrievalFilters, RetrievalRequest
from mnemos.contracts.workspace import Workspace
from mnemos.errors import NotFound, ValidationFailure
from mnemos.integrations.embeddings import HashEmbedder
from mnemos.services.retrieval_service import RetrievalService

NOW = datetime(2026, 11, 20, tzinfo=UTC)
WS = "ws-1"
USER = "user-a"


def row(
    chunk_id: str,
    *,
    distance: float | None = None,
    rank: float | None = None,
    ordinal: int = 0,
    status: str = "current",
) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "content": f"content of {chunk_id}",
        "ordinal": ordinal,
        "start_offset": 0,
        "end_offset": 10,
        "page_label": None,
        "section_label": None,
        "revision_status": status,
        "document_version_id": f"v-{chunk_id}",
        "version_number": 1,
        "source_id": "s-1",
        "source_title": "Source",
        "capture_ts": NOW.isoformat(),
        "distance": distance,
        "rank": rank,
    }


class FakeResult:
    def __init__(self, data: list[dict]) -> None:
        self.data = data


class FakeClient:
    def __init__(self, semantic: list[dict], lexical: list[dict]) -> None:
        self.semantic = semantic
        self.lexical = lexical
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name: str, params: dict) -> FakeClient:
        self.calls.append((name, params))
        return self

    def execute(self) -> FakeResult:
        name, _ = self.calls[-1]
        return FakeResult(self.semantic if name == "match_chunks" else self.lexical)


class FakeWorkspaces:
    def get(self, workspace_id: str) -> Workspace | None:
        if workspace_id != WS:
            return None
        return Workspace(
            id=WS, owner_id=USER, name="T", description="", created_at=NOW, updated_at=NOW
        )


def make_service(
    semantic: list[dict], lexical: list[dict], floor: float = 0.30
) -> RetrievalService:
    return RetrievalService(
        FakeClient(semantic, lexical),  # type: ignore[arg-type]
        FakeWorkspaces(),  # type: ignore[arg-type]
        embedder=HashEmbedder(),
        relevance_floor=floor,
    )


def request(**overrides: Any) -> RetrievalRequest:
    base: dict[str, Any] = {"workspace_id": WS, "query": "deadline"}
    base.update(overrides)
    return RetrievalRequest(**base)


class TestFusion:
    def test_both_signals_boost_rank(self) -> None:
        # c-both appears in both signals; c-sem only semantic; c-lex only lexical.
        service = make_service(
            semantic=[row("c-sem", distance=0.1), row("c-both", distance=0.2)],
            lexical=[row("c-both", rank=0.9), row("c-lex", rank=0.5)],
        )
        response = service.retrieve(USER, request())
        ids = [r.evidence.chunk_id for r in response.results]
        assert ids[0] == "c-both"  # fused score beats single-signal leaders
        assert set(ids) == {"c-both", "c-sem", "c-lex"}

    def test_scores_are_diagnostic_fields(self) -> None:
        service = make_service([row("c1", distance=0.25)], [row("c1", rank=0.7)])
        result = service.retrieve(USER, request()).results[0]
        assert result.score_semantic == pytest.approx(0.75)
        assert result.score_lexical == pytest.approx(0.7)
        assert result.combined_rank == 1

    def test_deterministic_ordering(self) -> None:
        semantic = [row(f"c{i}", distance=0.1 * i) for i in range(5)]
        first = make_service(semantic, []).retrieve(USER, request())
        second = make_service(semantic, []).retrieve(USER, request())
        assert [r.evidence.chunk_id for r in first.results] == [
            r.evidence.chunk_id for r in second.results
        ]


class TestFloorAndBounds:
    def test_empty_when_no_candidates(self) -> None:
        response = make_service([], []).retrieve(USER, request())
        assert response.results == []
        assert response.empty_reason and "No passages" in response.empty_reason
        assert response.searched.chunks_considered == 0

    def test_floor_rejects_weak_single_signal(self) -> None:
        # Single-signal rank-1 normalized score = 0.5; floor 0.6 rejects it.
        response = make_service([row("c1", distance=0.9)], [], floor=0.6).retrieve(USER, request())
        assert response.results == []
        assert response.empty_reason and "relevance floor" in response.empty_reason
        assert response.searched.chunks_considered == 1

    def test_limit_respected(self) -> None:
        semantic = [row(f"c{i}", distance=0.01 * i, ordinal=i) for i in range(15)]
        response = make_service(semantic, []).retrieve(USER, request(limit=3))
        assert len(response.results) == 3

    def test_over_limit_rejected_not_clamped(self) -> None:
        with pytest.raises(ValidationFailure, match="rejected"):
            make_service([], []).retrieve(USER, request(limit=MAX_PASSAGES + 1))

    def test_foreign_workspace_denied(self) -> None:
        with pytest.raises(NotFound):
            make_service([], []).retrieve(USER, request(workspace_id="ws-other"))


class TestEvidenceContract:
    def test_evidence_reference_complete(self) -> None:
        service = make_service([row("c1", distance=0.1)], [])
        evidence = service.retrieve(USER, request()).results[0].evidence
        assert evidence.chunk_id == "c1"
        assert evidence.workspace_id == WS
        assert evidence.version_number == 1
        assert evidence.location.start_offset == 0
        assert evidence.location.page_label is None  # honest null
        assert evidence.revision_status_at_retrieval == "current"

    def test_superseded_flag_passed_to_functions(self) -> None:
        client = FakeClient([], [])
        service = RetrievalService(client, FakeWorkspaces(), embedder=HashEmbedder())  # type: ignore[arg-type]
        service.retrieve(USER, request(filters=RetrievalFilters(include_superseded=True)))
        assert all(params["include_superseded"] is True for _, params in client.calls)

    def test_model_scoping_passed(self) -> None:
        client = FakeClient([], [])
        service = RetrievalService(client, FakeWorkspaces(), embedder=HashEmbedder())  # type: ignore[arg-type]
        service.retrieve(USER, request())
        semantic_params = next(p for name, p in client.calls if name == "match_chunks")
        assert semantic_params["embedding_model"] == HashEmbedder.model_id

    def test_source_filter_applied(self) -> None:
        r1, r2 = row("c1", distance=0.1), row("c2", distance=0.2)
        r2["source_id"] = "s-other"
        response = make_service([r1, r2], []).retrieve(
            USER, request(filters=RetrievalFilters(source_ids=["s-1"]))
        )
        assert [r.evidence.chunk_id for r in response.results] == ["c1"]

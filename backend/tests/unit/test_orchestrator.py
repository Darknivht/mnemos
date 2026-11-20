"""Orchestrator tests (Phase 4B): deterministic workflow, status rules,
baseline separation, failure propagation, direct-mode validation.

Uses scripted adapter + fake retrieval/persistence so control flow is tested
without a database or network.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from mnemos.agents.orchestrator import Orchestrator, derive_answer_status
from mnemos.contracts.generation import VerifiedClaim
from mnemos.contracts.knowledge import EvidenceReference, SourceLocation
from mnemos.contracts.retrieval import RetrievalResponse, RetrievalSearched, RetrievedPassage
from mnemos.integrations.openrouter import ModelResult, ModelTimeout, OpenRouterAdapter

NOW = datetime(2026, 11, 20, tzinfo=UTC)
WS = "ws-1"
USER = "user-a"


def passage(chunk_id: str = "ev1", content: str = "The deadline is Friday.") -> RetrievedPassage:
    return RetrievedPassage(
        evidence=EvidenceReference(
            chunk_id=chunk_id,
            source_id="s-1",
            document_version_id="v-1",
            workspace_id=WS,
            version_number=1,
            ordinal=0,
            source_title="Syllabus",
            location=SourceLocation(start_offset=0, end_offset=len(content)),
            capture_ts=NOW,
            revision_status_at_retrieval="current",
        ),
        content=content,
        combined_rank=1,
    )


def retrieval_response(passages: list[RetrievedPassage]) -> RetrievalResponse:
    return RetrievalResponse(
        results=passages,
        searched=RetrievalSearched(
            chunks_considered=len(passages), relevance_floor=0.3, strategy="test"
        ),
        empty_reason=None if passages else "No passages matched.",
    )


class ScriptedAdapter(OpenRouterAdapter):
    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def chat(self, messages, model_override=None, generation=None, json_schema=None):  # type: ignore[override]
        self.calls += 1
        item = self._responses.pop(0) if self._responses else "{}"
        if isinstance(item, Exception):
            raise item
        return ModelResult(content=item, model_id="test/model", settings={})


def make_orchestrator(
    responses: list[str | Exception],
    passages: list[RetrievedPassage],
    chunk_workspace: str = WS,
) -> tuple[Orchestrator, ScriptedAdapter, list[dict[str, Any]]]:
    adapter = ScriptedAdapter(responses)
    orchestrator = Orchestrator.__new__(Orchestrator)
    persisted: list[dict[str, Any]] = []

    class FakeRetrieval:
        def retrieve(self, user_id: str, request: Any) -> RetrievalResponse:
            return retrieval_response(passages)

    class FakeKnowledge:
        def get_chunk(self, chunk_id: str):
            from mnemos.contracts.knowledge import ChunkRecord

            content = next((p.content for p in passages if p.evidence.chunk_id == chunk_id), None)
            if content is None:
                return None
            return ChunkRecord(
                id=chunk_id,
                document_version_id="v-1",
                ordinal=0,
                content=content,
                content_hash="h",
                start_offset=0,
                end_offset=len(content),
                char_length=len(content),
                capture_ts=NOW,
                revision_status="current",
                chunking_method="test",
            )

        def chunk_scope(self, chunk_id: str):
            if any(p.evidence.chunk_id == chunk_id for p in passages):
                return "s-1", chunk_workspace
            return None

    from mnemos.services.generation_service import GenerationService
    from mnemos.services.verification_service import VerificationService

    orchestrator._client = None  # type: ignore[attr-defined]
    orchestrator._knowledge = FakeKnowledge()  # type: ignore[attr-defined]
    orchestrator._retrieval = FakeRetrieval()  # type: ignore[attr-defined]
    orchestrator._generation = GenerationService(adapter)  # type: ignore[attr-defined]
    orchestrator._verification = VerificationService(adapter, FakeKnowledge())  # type: ignore[attr-defined]

    def fake_persist(*args: Any, **kwargs: Any) -> None:
        persisted.append({"args": args})

    orchestrator._persist = fake_persist  # type: ignore[attr-defined]
    return orchestrator, adapter, persisted


GEN_OK = json.dumps(
    {
        "claims": [
            {"claim_id": "c1", "claim_text": "The deadline is Friday.", "evidence_ids": ["ev1"]}
        ],
        "declined": False,
        "decline_reason": None,
    }
)
VER_OK = json.dumps(
    {
        "judgements": [{"claim_id": "c1", "verdict": "supported", "reason": "stated directly"}],
        "candidate_conflicts": [],
    }
)


class TestStatusRules:
    def test_all_supported(self) -> None:
        claims = [
            VerifiedClaim(
                claim_id="c1",
                claim_text="x",
                evidence_ids=["e"],
                verdict="supported",
                verification_reason="",
            )
        ]
        assert derive_answer_status(claims, False, False) == "supported"

    def test_mixed_is_partly(self) -> None:
        claims = [
            VerifiedClaim(
                claim_id="c1",
                claim_text="x",
                evidence_ids=["e"],
                verdict="supported",
                verification_reason="",
            ),
            VerifiedClaim(
                claim_id="c2",
                claim_text="y",
                evidence_ids=["e"],
                verdict="unsupported",
                verification_reason="",
            ),
        ]
        assert derive_answer_status(claims, False, False) == "partly_supported"

    def test_conflict_dominates(self) -> None:
        claims = [
            VerifiedClaim(
                claim_id="c1",
                claim_text="x",
                evidence_ids=["e"],
                verdict="supported",
                verification_reason="",
            )
        ]
        assert derive_answer_status(claims, False, True) == "conflict"

    def test_verification_failed_is_unverified(self) -> None:
        claims = [
            VerifiedClaim(
                claim_id="c1",
                claim_text="x",
                evidence_ids=["e"],
                verdict="verification_failed",
                verification_reason="",
            )
        ]
        assert derive_answer_status(claims, True, False) == "unverified"


class TestWorkflow:
    def test_full_pipeline_supported(self) -> None:
        orchestrator, adapter, persisted = make_orchestrator([GEN_OK, VER_OK], [passage()])
        result = orchestrator.ask(USER, WS, "When is the deadline?")
        assert result.answer.answer_status == "supported"
        assert result.answer.claims[0].verdict == "supported"
        assert result.answer.evidence_refs[0]["chunk_id"] == "ev1"
        assert adapter.calls == 2  # generation + verification, deterministic order
        assert len(persisted) == 1

    def test_empty_retrieval_insufficient_no_model_calls(self) -> None:
        orchestrator, adapter, _ = make_orchestrator([], [])
        result = orchestrator.ask(USER, WS, "Unanswerable?")
        assert result.answer.answer_status == "insufficient_evidence"
        assert adapter.calls == 0

    def test_generation_decline_insufficient(self) -> None:
        decline = json.dumps({"claims": [], "declined": True, "decline_reason": "Not covered."})
        orchestrator, adapter, _ = make_orchestrator([decline], [passage()])
        result = orchestrator.ask(USER, WS, "q")
        assert result.answer.answer_status == "insufficient_evidence"
        assert adapter.calls == 1  # no verification call after decline

    def test_generation_failure_is_error_not_fabricated(self) -> None:
        orchestrator, _, _ = make_orchestrator([ModelTimeout("t")], [passage()])
        result = orchestrator.ask(USER, WS, "q")
        assert result.answer.answer_status == "error"
        assert result.answer.claims == []

    def test_verification_failure_unverified(self) -> None:
        orchestrator, _, _ = make_orchestrator([GEN_OK, ModelTimeout("t")], [passage()])
        result = orchestrator.ask(USER, WS, "q")
        assert result.answer.answer_status == "unverified"
        assert result.answer.claims[0].verdict == "verification_failed"

    def test_baseline_path_skips_verification(self) -> None:
        orchestrator, adapter, _ = make_orchestrator(["Plain baseline answer."], [passage()])
        result = orchestrator.ask(USER, WS, "q", baseline=True)
        assert adapter.calls == 1
        assert result.answer.answer_status == "unverified"
        assert result.answer.generation_meta.get("baseline") is True
        assert result.answer.claims == []

    def test_conflict_reported(self) -> None:
        gen_two = json.dumps(
            {
                "claims": [
                    {
                        "claim_id": "c1",
                        "claim_text": "The deadline is disputed.",
                        "evidence_ids": ["ev1", "ev2"],
                    }
                ],
                "declined": False,
                "decline_reason": None,
            }
        )
        ver_conflict = json.dumps(
            {
                "judgements": [{"claim_id": "c1", "verdict": "unsupported", "reason": "mixed"}],
                "candidate_conflicts": [
                    {
                        "claim_id": "c1",
                        "evidence_ids": ["ev1", "ev2"],
                        "description": "Different deadlines.",
                    }
                ],
            }
        )
        orchestrator, _, _ = make_orchestrator(
            [gen_two, ver_conflict], [passage("ev1"), passage("ev2", "The deadline is Monday.")]
        )
        result = orchestrator.ask(USER, WS, "q")
        assert result.answer.answer_status == "conflict"

    def test_foreign_evidence_never_verified(self) -> None:
        orchestrator, adapter, _ = make_orchestrator(
            [GEN_OK], [passage()], chunk_workspace="ws-OTHER"
        )
        result = orchestrator.ask(USER, WS, "q")
        # Generation ran; verification resolved nothing -> insufficient claim.
        assert result.answer.claims[0].verdict == "insufficient_evidence"
        assert result.answer.answer_status == "unverified"

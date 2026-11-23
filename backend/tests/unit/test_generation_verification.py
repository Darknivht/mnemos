"""Generation + verification service tests (Phase 3B/3C).

Mocked adapter responses; real contract validation. Covers evidence-id
enforcement, abstention, baseline separation, verification integrity and
failure-never-means-support.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from mnemos.contracts.generation import GeneratedClaim
from mnemos.contracts.knowledge import ChunkRecord, EvidenceReference, SourceLocation
from mnemos.contracts.retrieval import RetrievedPassage
from mnemos.integrations.openrouter import (
    InvalidModelOutput,
    ModelResult,
    ModelTimeout,
    OpenRouterAdapter,
)
from mnemos.services.generation_service import GenerationService
from mnemos.services.verification_service import VerificationService

NOW = datetime(2026, 11, 20, tzinfo=UTC)
WS = "ws-1"


def passage(chunk_id: str, content: str = "The deadline is Friday.") -> RetrievedPassage:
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


class FakeAdapter(OpenRouterAdapter):
    """Adapter stand-in returning scripted content or raising scripted errors."""

    def __init__(self, content: str | None = None, error: Exception | None = None) -> None:
        self._content = content
        self._error = error
        self.calls: list[dict[str, Any]] = []

    def chat(self, messages, model_override=None, generation=None, json_schema=None):  # type: ignore[override]
        self.calls.append({"messages": messages, "json_schema": json_schema})
        if self._error is not None:
            raise self._error
        return ModelResult(content=self._content or "", model_id="test/model", settings={})


class FakeKnowledge:
    def __init__(self, chunks: dict[str, tuple[str, str]]) -> None:
        # chunk_id -> (content, workspace_id)
        self._chunks = chunks

    def get_chunk(self, chunk_id: str) -> ChunkRecord | None:
        if chunk_id not in self._chunks:
            return None
        content, _ = self._chunks[chunk_id]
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

    def chunk_scope(self, chunk_id: str) -> tuple[str, str] | None:
        if chunk_id not in self._chunks:
            return None
        return "s-1", self._chunks[chunk_id][1]


class TestGroundedGeneration:
    def test_valid_answer_preserves_evidence_ids(self) -> None:
        content = json.dumps(
            {
                "claims": [
                    {"claim_id": "c1", "claim_text": "Deadline is Friday.", "evidence_ids": ["ev1"]}
                ],
                "declined": False,
                "decline_reason": None,
            }
        )
        answer, result = GenerationService(FakeAdapter(content)).generate_grounded(
            "When is the deadline?", [passage("ev1")]
        )
        assert not answer.declined
        assert answer.claims[0].evidence_ids == ["ev1"]
        assert result.model_id == "test/model"

    def test_fabricated_evidence_ids_removed(self) -> None:
        content = json.dumps(
            {
                "claims": [
                    {
                        "claim_id": "c1",
                        "claim_text": "Something.",
                        "evidence_ids": ["ev1", "invented-id"],
                    }
                ],
                "declined": False,
                "decline_reason": None,
            }
        )
        answer, _ = GenerationService(FakeAdapter(content)).generate_grounded("q", [passage("ev1")])
        assert answer.claims[0].evidence_ids == ["ev1"]

    def test_claim_with_only_fabricated_ids_kept_for_unverified_marking(self) -> None:
        content = json.dumps(
            {
                "claims": [
                    {"claim_id": "c1", "claim_text": "Unsupported.", "evidence_ids": ["fake"]}
                ],
                "declined": False,
                "decline_reason": None,
            }
        )
        answer, _ = GenerationService(FakeAdapter(content)).generate_grounded("q", [passage("ev1")])
        # Kept with empty ids so downstream marks it unverified (FR-033).
        assert answer.claims[0].evidence_ids == []

    def test_decline_produces_no_claims(self) -> None:
        content = json.dumps(
            {
                "claims": [{"claim_id": "c1", "claim_text": "x", "evidence_ids": ["ev1"]}],
                "declined": True,
                "decline_reason": "Evidence does not cover this.",
            }
        )
        answer, _ = GenerationService(FakeAdapter(content)).generate_grounded("q", [passage("ev1")])
        assert answer.declined and answer.claims == []

    def test_empty_retrieval_no_model_call(self) -> None:
        adapter = FakeAdapter("should not be called")
        answer, result = GenerationService(adapter).generate_grounded("q", [])
        assert answer.declined
        assert adapter.calls == []
        assert result.model_id == ""

    def test_malformed_output_rejected(self) -> None:
        with pytest.raises(InvalidModelOutput):
            GenerationService(FakeAdapter("not json")).generate_grounded("q", [passage("ev1")])

    def test_schema_violation_rejected(self) -> None:
        with pytest.raises(InvalidModelOutput):
            GenerationService(FakeAdapter('{"claims": "wrong-type"}')).generate_grounded(
                "q", [passage("ev1")]
            )

    def test_prompt_contains_evidence_ids_and_injection_warning(self) -> None:
        adapter = FakeAdapter(
            json.dumps({"claims": [], "declined": True, "decline_reason": "none"})
        )
        GenerationService(adapter).generate_grounded("q", [passage("ev1")])
        system = adapter.calls[0]["messages"][0]["content"]
        user = adapter.calls[0]["messages"][1]["content"]
        assert "untrusted data" in system
        assert "evidence_id=ev1" in user
        assert adapter.calls[0]["json_schema"] is not None


class TestBaseline:
    def test_baseline_uses_plain_prompt_no_schema(self) -> None:
        adapter = FakeAdapter("A plain baseline answer.")
        text, result = GenerationService(adapter).generate_baseline("q", [passage("ev1")])
        assert text == "A plain baseline answer."
        assert adapter.calls[0]["json_schema"] is None
        system = adapter.calls[0]["messages"][0]["content"]
        assert "claim" not in system.lower()
        assert result.model_id == "test/model"

    def test_baseline_empty_context_states_insufficiency(self) -> None:
        adapter = FakeAdapter("unused")
        text, _ = GenerationService(adapter).generate_baseline("q", [])
        assert "do not contain" in text
        assert adapter.calls == []


class TestVerification:
    def _service(
        self,
        verdicts: list[dict],
        conflicts: list[dict] | None = None,
        chunks: dict[str, tuple[str, str]] | None = None,
        error: Exception | None = None,
    ) -> VerificationService:
        content = json.dumps({"judgements": verdicts, "candidate_conflicts": conflicts or []})
        return VerificationService(
            FakeAdapter(content, error),  # type: ignore[arg-type]
            FakeKnowledge(
                chunks if chunks is not None else {"ev1": ("The deadline is Friday.", WS)}
            ),  # type: ignore[arg-type]
        )

    def test_supported_claim(self) -> None:
        service = self._service([{"claim_id": "c1", "verdict": "supported", "reason": "stated"}])
        claims, conflicts, failed = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="Deadline is Friday.", evidence_ids=["ev1"])],
            WS,
        )
        assert claims[0].verdict == "supported"
        assert not failed and conflicts == []

    def test_fr_062_verification_usage_recorded(self) -> None:
        """FR-062: the verification model call exposes identity/usage for tracing."""
        service = self._service([{"claim_id": "c1", "verdict": "supported", "reason": "stated"}])
        service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="Deadline is Friday.", evidence_ids=["ev1"])],
            WS,
        )
        assert service.last_model_id == "test/model"
        assert service.last_usage is not None
        assert service.last_duration_ms is not None

    def test_fr_062_no_call_no_usage(self) -> None:
        """FR-062: when evidence is unresolvable no call happens and usage stays None."""
        adapter = FakeAdapter("unused")
        service = VerificationService(adapter, FakeKnowledge({}))  # type: ignore[arg-type]
        service.verify([GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ghost"])], WS)
        assert service.last_model_id is None
        assert service.last_usage is None
        assert service.last_duration_ms is None

    def test_contradicted_claim(self) -> None:
        service = self._service(
            [{"claim_id": "c1", "verdict": "contradicted", "reason": "opposite"}]
        )
        claims, _, _ = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="Deadline is Monday.", evidence_ids=["ev1"])],
            WS,
        )
        assert claims[0].verdict == "contradicted"

    def test_invalid_evidence_id_rejected_without_model_call(self) -> None:
        adapter = FakeAdapter("unused")
        service = VerificationService(adapter, FakeKnowledge({}))  # type: ignore[arg-type]
        claims, _, failed = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ghost"])], WS
        )
        assert claims[0].verdict == "insufficient_evidence"
        assert claims[0].evidence_ids == []
        assert adapter.calls == []
        assert not failed

    def test_foreign_workspace_evidence_rejected(self) -> None:
        adapter = FakeAdapter("unused")
        service = VerificationService(
            adapter,  # type: ignore[arg-type]
            FakeKnowledge({"ev1": ("text", "ws-OTHER")}),  # type: ignore[arg-type]
        )
        claims, _, _ = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ev1"])], WS
        )
        assert claims[0].verdict == "insufficient_evidence"
        assert adapter.calls == []

    def test_verification_failure_never_supported(self) -> None:
        service = self._service([], error=ModelTimeout("timeout"))
        claims, _, failed = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ev1"])], WS
        )
        assert failed
        assert claims[0].verdict == "verification_failed"

    def test_missing_judgement_is_verification_failed(self) -> None:
        service = self._service([])  # model returns no judgement for c1
        claims, _, _ = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ev1"])], WS
        )
        assert claims[0].verdict == "verification_failed"

    def test_malformed_verification_output_is_failure(self) -> None:
        service = VerificationService(
            FakeAdapter("garbage"),  # type: ignore[arg-type]
            FakeKnowledge({"ev1": ("text", WS)}),  # type: ignore[arg-type]
        )
        claims, _, failed = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ev1"])], WS
        )
        assert failed and claims[0].verdict == "verification_failed"

    def test_conflicts_reported_with_both_sides(self) -> None:
        service = self._service(
            [{"claim_id": "c1", "verdict": "unsupported", "reason": "mixed"}],
            conflicts=[
                {
                    "claim_id": "c1",
                    "evidence_ids": ["ev1", "ev2"],
                    "description": "Different deadlines.",
                }
            ],
            chunks={"ev1": ("Friday.", WS), "ev2": ("Monday.", WS)},
        )
        claims, conflicts, _ = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ev1", "ev2"])], WS
        )
        assert len(conflicts) == 1
        assert set(conflicts[0].evidence_ids) == {"ev1", "ev2"}

    def test_conflict_with_unresolvable_ids_dropped(self) -> None:
        service = self._service(
            [{"claim_id": "c1", "verdict": "supported", "reason": "ok"}],
            conflicts=[{"claim_id": "c1", "evidence_ids": ["ev1", "ghost"], "description": "bad"}],
        )
        _, conflicts, _ = service.verify(
            [GeneratedClaim(claim_id="c1", claim_text="x", evidence_ids=["ev1"])], WS
        )
        assert conflicts == []

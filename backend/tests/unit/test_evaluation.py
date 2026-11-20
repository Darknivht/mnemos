"""Evaluation metric/scoring tests (Phase 3A/4C) — pure computation, offline."""

from __future__ import annotations

import pytest

from mnemos.contracts.generation import GroundedAnswer, VerifiedClaim
from mnemos.evaluation.corpus import CASES, DOCUMENTS, eval_cases
from mnemos.evaluation.metrics import aggregate, retrieval_metrics
from mnemos.evaluation.scoring import aggregate_scores, score_case


class TestRetrievalMetrics:
    def test_perfect_ranking(self) -> None:
        m = retrieval_metrics(["a", "b"], {"a", "b"}, k=2)
        assert m.recall_at_k == 1.0
        assert m.precision_at_k == 1.0
        assert m.mrr == 1.0
        assert m.ndcg_at_k == pytest.approx(1.0)

    def test_no_hits(self) -> None:
        m = retrieval_metrics(["x", "y"], {"a"}, k=2)
        assert m.recall_at_k == 0.0 and m.mrr == 0.0 and m.ndcg_at_k == 0.0

    def test_partial_recall(self) -> None:
        m = retrieval_metrics(["a", "x"], {"a", "b"}, k=2)
        assert m.recall_at_k == 0.5
        assert m.precision_at_k == 0.5
        assert m.mrr == 1.0

    def test_mrr_second_position(self) -> None:
        m = retrieval_metrics(["x", "a"], {"a"}, k=2)
        assert m.mrr == 0.5

    def test_ndcg_penalizes_late_relevant(self) -> None:
        early = retrieval_metrics(["a", "x"], {"a"}, k=2)
        late = retrieval_metrics(["x", "a"], {"a"}, k=2)
        assert early.ndcg_at_k > late.ndcg_at_k

    def test_invalid_k_rejected(self) -> None:
        with pytest.raises(ValueError):
            retrieval_metrics([], set(), k=0)

    def test_aggregate(self) -> None:
        agg = aggregate([retrieval_metrics(["a"], {"a"}, 1), retrieval_metrics(["x"], {"a"}, 1)])
        assert agg["recall_at_k"] == 0.5


class TestDataset:
    def test_all_five_scenarios_present(self) -> None:
        categories = {c.category for c in CASES}
        assert categories == {"direct", "multi_passage", "revised", "conflict", "unanswerable"}

    def test_dev_split_separated(self) -> None:
        assert all(c.split == "eval" for c in eval_cases("eval"))
        assert all(c.split == "dev" for c in eval_cases("dev"))

    def test_corpus_synthetic_and_documents_exist(self) -> None:
        doc_ids = {d.doc_id for d in DOCUMENTS}
        for case in CASES:
            for doc_id in case.relevant_doc_ids:
                assert doc_id in doc_ids

    def test_revised_case_forbids_stale_current_claim(self) -> None:
        revised = next(c for c in CASES if c.category == "revised")
        assert revised.forbidden_substrings


def answer(status: str, claims: list[VerifiedClaim], text: str) -> GroundedAnswer:
    return GroundedAnswer(
        answer_text=text,
        claims=claims,
        answer_status=status,
        evidence_refs=[],
        model_id="test/model",
    )


def claim(verdict: str, refs: list[str]) -> VerifiedClaim:
    return VerifiedClaim(
        claim_id="c1", claim_text="x", evidence_ids=refs, verdict=verdict, verification_reason=""
    )


class TestScoring:
    def test_direct_correct_and_supported(self) -> None:
        case = next(c for c in CASES if c.case_id == "direct-01")
        score = score_case(
            case,
            answer(
                "supported", [claim("supported", ["e1"])], "The coordinator is Dr. Amina Bello."
            ),
            100,
            2,
            50,
            20,
        )
        assert score.answer_correct and score.behaviour_correct
        assert score.attribution_precision == 1.0
        assert score.evidence_coverage == 1.0

    def test_correct_but_unsupported_citation_no_attribution_credit(self) -> None:
        case = next(c for c in CASES if c.case_id == "direct-01")
        score = score_case(
            case,
            answer("partly_supported", [claim("unsupported", ["e1"])], "Amina Bello coordinates."),
            100,
            2,
            50,
            20,
        )
        assert score.answer_correct  # whole-answer correct
        assert score.attribution_precision == 0.0  # attribution NOT credited

    def test_abstention_on_unanswerable(self) -> None:
        case = next(c for c in CASES if c.category == "unanswerable")
        score = score_case(case, answer("insufficient_evidence", [], "Not in corpus."), 50, 0, 0, 0)
        assert score.behaviour_correct and score.abstained
        assert not score.false_abstention

    def test_false_abstention_penalized(self) -> None:
        case = next(c for c in CASES if c.case_id == "direct-01")
        score = score_case(case, answer("insufficient_evidence", [], "Cannot answer."), 50, 0, 0, 0)
        assert score.false_abstention
        assert not score.answer_correct

    def test_conflict_reporting(self) -> None:
        case = next(c for c in CASES if c.category == "conflict")
        score = score_case(case, answer("conflict", [], "Sources disagree."), 100, 2, 50, 20)
        assert score.conflict_reported and score.behaviour_correct

    def test_update_correctness(self) -> None:
        case = next(c for c in CASES if c.category == "revised")
        good = score_case(
            case,
            answer("supported", [claim("supported", ["e"])], "The deadline is 12 December 2026."),
            100,
            2,
            50,
            20,
        )
        assert good.used_current
        stale = score_case(
            case,
            answer(
                "supported", [claim("supported", ["e"])], "5 December 2026 is the current deadline."
            ),
            100,
            2,
            50,
            20,
        )
        assert not stale.used_current

    def test_aggregate_shape(self) -> None:
        scores = [
            score_case(
                c,
                answer(
                    "insufficient_evidence" if c.expected_behaviour == "abstain" else "supported",
                    [],
                    "Amina Bello PRJ-2026-0142 Building C 204 portal 12 December",
                ),
                100,
                1,
                10,
                5,
            )
            for c in eval_cases("eval")
        ]
        agg = aggregate_scores(scores)
        assert agg["cases"] == len(eval_cases("eval"))
        assert "latency_median_ms" in agg and "total_model_calls" in agg

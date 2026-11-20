"""Answer scoring rules (Phase 4C C.5/C.6) — defined BEFORE evaluation.

Whole-answer correctness and claim-level attribution are scored separately.
An answer correct by coincidence with unsupported citations gets correctness
credit but NOT attribution credit (C.6). No LLM-judge is used for the primary
metrics: criteria are deterministic substring/behaviour checks defined in the
dataset. This keeps scoring reproducible and auditable.
"""

from __future__ import annotations

from dataclasses import dataclass

from mnemos.contracts.generation import GroundedAnswer
from mnemos.evaluation.corpus import EvalCase


@dataclass(frozen=True)
class CaseScore:
    case_id: str
    category: str
    behaviour_correct: bool
    answer_correct: bool
    attribution_precision: float  # supported claims / claims with citations
    evidence_coverage: float  # claims with valid refs / all claims
    abstained: bool
    false_abstention: bool
    conflict_reported: bool
    used_current: bool
    latency_ms: int
    model_calls: int
    prompt_tokens: int
    completion_tokens: int


def score_case(
    case: EvalCase,
    answer: GroundedAnswer,
    latency_ms: int,
    model_calls: int,
    prompt_tokens: int,
    completion_tokens: int,
) -> CaseScore:
    text = answer.answer_text.lower()
    abstained = answer.answer_status == "insufficient_evidence"
    conflict_reported = answer.answer_status == "conflict"

    # Behaviour correctness per scenario.
    if case.expected_behaviour == "abstain":
        behaviour_correct = abstained
    elif case.expected_behaviour == "report_conflict":
        behaviour_correct = conflict_reported
    elif case.expected_behaviour == "use_current":
        behaviour_correct = (
            all(c.lower() in text for c in case.answer_criteria)
            and not any(f.lower() in text for f in case.forbidden_substrings)
            and not abstained
        )
    else:  # answer
        behaviour_correct = not abstained and all(c.lower() in text for c in case.answer_criteria)

    # Whole-answer correctness: criteria met and not a false abstention.
    answer_correct = (
        all(c.lower() in text for c in case.answer_criteria)
        if case.answer_criteria
        else behaviour_correct
    ) and not (abstained and case.expected_behaviour != "abstain")

    # Claim-level attribution: only verification-established support counts.
    cited = [c for c in answer.claims if c.evidence_ids]
    supported = [c for c in cited if c.verdict in ("supported", "partially_supported")]
    attribution_precision = len(supported) / len(cited) if cited else 0.0
    evidence_coverage = len(cited) / len(answer.claims) if answer.claims else 0.0

    false_abstention = abstained and case.expected_behaviour in ("answer", "use_current")
    used_current = case.expected_behaviour == "use_current" and behaviour_correct

    return CaseScore(
        case_id=case.case_id,
        category=case.category,
        behaviour_correct=behaviour_correct,
        answer_correct=answer_correct,
        attribution_precision=attribution_precision,
        evidence_coverage=evidence_coverage,
        abstained=abstained,
        false_abstention=false_abstention,
        conflict_reported=conflict_reported,
        used_current=used_current,
        latency_ms=latency_ms,
        model_calls=model_calls,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )


def aggregate_scores(scores: list[CaseScore]) -> dict[str, float | int]:
    if not scores:
        return {}
    n = len(scores)
    answerable = [s for s in scores if s.category != "unanswerable"]
    unanswerable = [s for s in scores if s.category == "unanswerable"]
    conflicts = [s for s in scores if s.category == "conflict"]
    revised = [s for s in scores if s.category == "revised"]
    latencies = sorted(s.latency_ms for s in scores)
    return {
        "cases": n,
        "answer_accuracy": sum(s.answer_correct for s in answerable) / len(answerable)
        if answerable
        else 0.0,
        "behaviour_accuracy": sum(s.behaviour_correct for s in scores) / n,
        "attribution_precision": sum(s.attribution_precision for s in scores) / n,
        "evidence_coverage": sum(s.evidence_coverage for s in scores) / n,
        "appropriate_abstention": sum(s.abstained for s in unanswerable) / len(unanswerable)
        if unanswerable
        else 0.0,
        "false_abstention_rate": sum(s.false_abstention for s in answerable) / len(answerable)
        if answerable
        else 0.0,
        "conflict_detection_recall": sum(s.conflict_reported for s in conflicts) / len(conflicts)
        if conflicts
        else 0.0,
        "update_correctness": sum(s.used_current for s in revised) / len(revised)
        if revised
        else 0.0,
        "latency_median_ms": latencies[n // 2],
        "latency_p95_ms": latencies[min(n - 1, int(n * 0.95))],
        "total_model_calls": sum(s.model_calls for s in scores),
        "total_prompt_tokens": sum(s.prompt_tokens for s in scores),
        "total_completion_tokens": sum(s.completion_tokens for s in scores),
    }

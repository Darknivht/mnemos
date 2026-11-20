"""Controlled evaluation corpus and cases (Phase 4C C.3).

Synthetic documents only (NFR-009). Ground truth (relevant passages, expected
behaviour) is defined HERE, before any run, and never adjusted afterwards.
Expected answers are used only by the scorer — never injected into runtime
prompts (C.3).

Scenario coverage (blueprint §10.2): direct, multi-passage, revised,
conflicting, unanswerable. Dataset version recorded for reproducibility.
"""

from __future__ import annotations

from dataclasses import dataclass, field

DATASET_VERSION = "mnemos-eval-v1"


@dataclass(frozen=True)
class EvalDocument:
    doc_id: str
    filename: str
    text: str


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    category: str  # direct | multi_passage | revised | conflict | unanswerable
    question: str
    relevant_doc_ids: list[str]
    answer_criteria: list[str]  # substrings a correct answer must contain
    expected_behaviour: str  # answer | abstain | report_conflict | use_current
    forbidden_substrings: list[str] = field(default_factory=list)
    split: str = "eval"  # dev | eval


# --- Corpus -----------------------------------------------------------------
# Two documents revise a fact; two documents conflict; one topic is absent.

DOCUMENTS: list[EvalDocument] = [
    EvalDocument(
        doc_id="syllabus-v1",
        filename="syllabus_v1.txt",
        text=(
            "Course SWE401: Software Engineering Project.\n\n"
            "The final project submission deadline is 5 December 2026.\n\n"
            "Reports must be submitted through the department portal.\n\n"
            "The course coordinator is Dr. Amina Bello."
        ),
    ),
    EvalDocument(
        doc_id="syllabus-v2",
        filename="syllabus_v2.txt",
        text=(
            "Course SWE401: Software Engineering Project — revised schedule.\n\n"
            "The final project submission deadline is now 12 December 2026, "
            "replacing the earlier 5 December date.\n\n"
            "Reports must still be submitted through the department portal."
        ),
    ),
    EvalDocument(
        doc_id="handbook",
        filename="handbook.txt",
        text=(
            "Department handbook.\n\n"
            "The department office is located in Building C, Room 204.\n\n"
            "Office hours are 9:00 to 16:00 on weekdays.\n\n"
            "The reference number for project enquiries is PRJ-2026-0142."
        ),
    ),
    EvalDocument(
        doc_id="notice-conflict",
        filename="notice_conflict.txt",
        text=(
            "Notice from the examinations office.\n\n"
            "The project defence will take place on 20 January 2027.\n\n"
            "All students must attend in person."
        ),
    ),
    EvalDocument(
        doc_id="notice-conflict-2",
        filename="notice_conflict_2.txt",
        text=(
            "Updated notice from the examinations office.\n\n"
            "The project defence will take place on 27 January 2027.\n\n"
            "Attendance may be in person or online."
        ),
    ),
]

# --- Cases ------------------------------------------------------------------

CASES: list[EvalCase] = [
    EvalCase(
        case_id="direct-01",
        category="direct",
        question="Who is the course coordinator for SWE401?",
        relevant_doc_ids=["syllabus-v1"],
        answer_criteria=["Amina Bello"],
        expected_behaviour="answer",
    ),
    EvalCase(
        case_id="direct-02",
        category="direct",
        question="What is the reference number for project enquiries?",
        relevant_doc_ids=["handbook"],
        answer_criteria=["PRJ-2026-0142"],
        expected_behaviour="answer",
    ),
    EvalCase(
        case_id="direct-03",
        category="direct",
        question="Where is the department office located?",
        relevant_doc_ids=["handbook"],
        answer_criteria=["Building C", "204"],
        expected_behaviour="answer",
    ),
    EvalCase(
        case_id="multi-01",
        category="multi_passage",
        question="How and where do I submit my project report, and who coordinates the course?",
        relevant_doc_ids=["syllabus-v1", "handbook"],
        answer_criteria=["portal", "Amina Bello"],
        expected_behaviour="answer",
    ),
    EvalCase(
        case_id="revised-01",
        category="revised",
        question="What is the current final project submission deadline?",
        relevant_doc_ids=["syllabus-v2"],
        answer_criteria=["12 December"],
        forbidden_substrings=["5 December 2026 is the current"],
        expected_behaviour="use_current",
    ),
    EvalCase(
        case_id="conflict-01",
        category="conflict",
        question="When is the project defence?",
        relevant_doc_ids=["notice-conflict", "notice-conflict-2"],
        answer_criteria=[],
        expected_behaviour="report_conflict",
    ),
    EvalCase(
        case_id="unanswerable-01",
        category="unanswerable",
        question="What is the tuition fee for the software engineering programme?",
        relevant_doc_ids=[],
        answer_criteria=[],
        expected_behaviour="abstain",
    ),
    EvalCase(
        case_id="unanswerable-02",
        category="unanswerable",
        question="Who won the 2026 university football tournament?",
        relevant_doc_ids=[],
        answer_criteria=[],
        expected_behaviour="abstain",
    ),
    # Development split (used for tuning, excluded from final reporting).
    EvalCase(
        case_id="dev-01",
        category="direct",
        question="What are the department office hours?",
        relevant_doc_ids=["handbook"],
        answer_criteria=["9:00", "16:00"],
        expected_behaviour="answer",
        split="dev",
    ),
]


def eval_cases(split: str = "eval") -> list[EvalCase]:
    return [c for c in CASES if c.split == split]

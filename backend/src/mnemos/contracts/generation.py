"""Generation and verification contracts (Phase 3B/3C, blueprint §6.2/6.3).

Model outputs are untrusted input: every structured response is validated
against these models before downstream use (FR-061). Evidence ids must come
from the supplied set (FR-032/034) — enforced by services, not the model.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ClaimVerdict = Literal[
    "supported",
    "partially_supported",
    "unsupported",
    "contradicted",
    "insufficient_evidence",
    "verification_failed",
]
AnswerStatus = Literal[
    "supported",
    "partly_supported",
    "unsupported",
    "unverified",
    "insufficient_evidence",
    "conflict",
    "error",
]


class GeneratedClaim(BaseModel):
    claim_id: str = Field(min_length=1, max_length=40)
    claim_text: str = Field(min_length=1, max_length=2000)
    evidence_ids: list[str] = Field(default_factory=list)


class GeneratedAnswer(BaseModel):
    """Schema the generation model must produce (validated, never trusted)."""

    claims: list[GeneratedClaim] = Field(default_factory=list, max_length=30)
    declined: bool = False
    decline_reason: str | None = None


class ClaimJudgement(BaseModel):
    claim_id: str
    verdict: ClaimVerdict
    reason: str = Field(default="", max_length=1000)


class CandidateConflict(BaseModel):
    claim_id: str
    evidence_ids: list[str] = Field(min_length=2)
    description: str = Field(max_length=1000)


class VerificationOutput(BaseModel):
    """Schema the verification model must produce."""

    judgements: list[ClaimJudgement] = Field(default_factory=list)
    candidate_conflicts: list[CandidateConflict] = Field(default_factory=list)


class VerifiedClaim(BaseModel):
    claim_id: str
    claim_text: str
    evidence_ids: list[str]
    verdict: ClaimVerdict
    verification_reason: str


class GroundedAnswer(BaseModel):
    """Final persisted answer structure (B.4)."""

    answer_text: str
    claims: list[VerifiedClaim]
    answer_status: AnswerStatus
    evidence_refs: list[dict[str, object]]
    model_id: str | None
    generation_meta: dict[str, object] = Field(default_factory=dict)
    decline_reason: str | None = None


GENERATION_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim_id": {"type": "string"},
                    "claim_text": {"type": "string"},
                    "evidence_ids": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["claim_id", "claim_text", "evidence_ids"],
                "additionalProperties": False,
            },
        },
        "declined": {"type": "boolean"},
        "decline_reason": {"type": ["string", "null"]},
    },
    "required": ["claims", "declined", "decline_reason"],
    "additionalProperties": False,
}

VERIFICATION_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "judgements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim_id": {"type": "string"},
                    "verdict": {
                        "type": "string",
                        "enum": [
                            "supported",
                            "partially_supported",
                            "unsupported",
                            "contradicted",
                            "insufficient_evidence",
                            "verification_failed",
                        ],
                    },
                    "reason": {"type": "string"},
                },
                "required": ["claim_id", "verdict", "reason"],
                "additionalProperties": False,
            },
        },
        "candidate_conflicts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim_id": {"type": "string"},
                    "evidence_ids": {"type": "array", "items": {"type": "string"}},
                    "description": {"type": "string"},
                },
                "required": ["claim_id", "evidence_ids", "description"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["judgements", "candidate_conflicts"],
    "additionalProperties": False,
}

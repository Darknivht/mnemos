"""Retrieval contracts (Phase 3A, blueprint §6.1).

Scores are ranking signals only — never presented as evidence of support
(FR-027). Evidence references are the stable provenance objects from
contracts.knowledge; retrieval never invents identifiers.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from mnemos.contracts.knowledge import EvidenceReference

MAX_PASSAGES = 20  # hard bound; requests above are rejected, not clamped (FR-025)
DEFAULT_PASSAGES = 8
RELEVANCE_FLOOR = 0.30  # combined-score floor; initial value, tuned in 4C (TD-13)
RRF_K = 60  # reciprocal rank fusion constant (ADR-013)


class RetrievalFilters(BaseModel):
    include_superseded: bool = False
    source_ids: list[str] | None = None
    source_type: str | None = None


class RetrievalRequest(BaseModel):
    workspace_id: str
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=DEFAULT_PASSAGES, ge=1)
    filters: RetrievalFilters = Field(default_factory=RetrievalFilters)


class RetrievedPassage(BaseModel):
    evidence: EvidenceReference
    content: str
    score_semantic: float | None = None
    score_lexical: float | None = None
    combined_rank: int


class RetrievalSearched(BaseModel):
    chunks_considered: int
    relevance_floor: float
    strategy: str


class RetrievalResponse(BaseModel):
    results: list[RetrievedPassage]
    searched: RetrievalSearched
    empty_reason: str | None = None

"""Hybrid retrieval service (Phase 3A, FR-020..028, ADR-013).

Pipeline: validate → embed query (same model as corpus) → semantic search
(pgvector cosine) + lexical search (PostgreSQL FTS) in parallel → reciprocal
rank fusion → relevance floor → bounded results with stable evidence refs.

Deterministic outside the embedding call; scores are diagnostic only.
Superseded chunks excluded unless explicitly requested (FR-023/024).
Workspace scoping enforced by RLS invoker functions AND service checks.
"""

from __future__ import annotations

from typing import Any

from supabase import Client

from mnemos.contracts.knowledge import EvidenceReference, SourceLocation
from mnemos.contracts.retrieval import (
    MAX_PASSAGES,
    RELEVANCE_FLOOR,
    RRF_K,
    RetrievalRequest,
    RetrievalResponse,
    RetrievalSearched,
    RetrievedPassage,
)
from mnemos.db.repository import WorkspaceRepository
from mnemos.errors import NotFound, ValidationFailure
from mnemos.integrations.embeddings import Embedder, get_embedder
from mnemos.logging import get_logger

_logger = get_logger("mnemos.retrieval")

_CANDIDATES_PER_SIGNAL = 20


def _rows(data: object) -> list[dict[str, Any]]:
    """Narrow PostgREST's JSON union to a list of row dicts."""
    if not isinstance(data, list):
        return []
    return [dict(item) for item in data if isinstance(item, dict)]


class RetrievalService:
    def __init__(
        self,
        client: Client,
        workspaces: WorkspaceRepository,
        embedder: Embedder | None = None,
        relevance_floor: float = RELEVANCE_FLOOR,
    ) -> None:
        self._client = client
        self._workspaces = workspaces
        self._embedder = embedder or get_embedder()
        self._floor = relevance_floor

    def retrieve(self, user_id: str, request: RetrievalRequest) -> RetrievalResponse:
        if request.limit > MAX_PASSAGES:
            raise ValidationFailure(
                f"limit must be <= {MAX_PASSAGES}; requests are rejected, not clamped."
            )
        workspace = self._workspaces.get(request.workspace_id)
        if workspace is None:
            raise NotFound("Workspace not found.")

        query = request.query.strip()
        if not query:
            raise ValidationFailure("The query is empty.")

        query_vector = self._embedder.embed([query])[0]

        semantic = self._client.rpc(
            "match_chunks",
            {
                "query_embedding": query_vector,
                "ws_id": request.workspace_id,
                "match_count": _CANDIDATES_PER_SIGNAL,
                "include_superseded": request.filters.include_superseded,
                "embedding_model": self._embedder.model_id,
            },
        ).execute()
        lexical = self._client.rpc(
            "lexical_chunks",
            {
                "query_text": query,
                "ws_id": request.workspace_id,
                "match_count": _CANDIDATES_PER_SIGNAL,
                "include_superseded": request.filters.include_superseded,
            },
        ).execute()

        semantic_rows = _rows(semantic.data)
        lexical_rows = _rows(lexical.data)

        # Optional source filters applied post-query (server-side, deterministic).
        if request.filters.source_ids:
            allowed = set(request.filters.source_ids)
            semantic_rows = [r for r in semantic_rows if r["source_id"] in allowed]
            lexical_rows = [r for r in lexical_rows if r["source_id"] in allowed]

        fused = self._fuse(semantic_rows, lexical_rows)
        considered = len({r["chunk_id"] for r in semantic_rows + lexical_rows})

        results: list[RetrievedPassage] = []
        for rank, (row, score) in enumerate(fused, start=1):
            if score < self._floor:
                continue
            if len(results) >= request.limit:
                break
            results.append(
                RetrievedPassage(
                    evidence=EvidenceReference(
                        chunk_id=row["chunk_id"],
                        source_id=row["source_id"],
                        document_version_id=row["document_version_id"],
                        workspace_id=request.workspace_id,
                        version_number=row["version_number"],
                        ordinal=row["ordinal"],
                        source_title=row["source_title"],
                        location=SourceLocation(
                            start_offset=row["start_offset"],
                            end_offset=row["end_offset"],
                            page_label=row.get("page_label"),
                            section_label=row.get("section_label"),
                        ),
                        capture_ts=row["capture_ts"],
                        revision_status_at_retrieval=row["revision_status"],
                    ),
                    content=row["content"],
                    score_semantic=row.get("_semantic"),
                    score_lexical=row.get("_lexical"),
                    combined_rank=rank,
                )
            )

        empty_reason = None
        if not results:
            if considered == 0:
                empty_reason = "No passages matched the query in this workspace."
            else:
                empty_reason = (
                    f"{considered} candidate passages were considered but none met the "
                    f"relevance floor ({self._floor:.2f})."
                )
        return RetrievalResponse(
            results=results,
            searched=RetrievalSearched(
                chunks_considered=considered,
                relevance_floor=self._floor,
                strategy=f"rrf(k={RRF_K}) over cosine+fts",
            ),
            empty_reason=empty_reason,
        )

    @staticmethod
    def _fuse(
        semantic_rows: list[dict[str, Any]], lexical_rows: list[dict[str, Any]]
    ) -> list[tuple[dict[str, Any], float]]:
        """Reciprocal Rank Fusion (ADR-013).

        score(d) = sum over signals of 1 / (k + rank_in_signal), ranks 1-based.
        Normalized to [0,1] by dividing by the maximum possible (2 signals).
        Tie-break: better semantic distance, then chunk ordinal (deterministic).
        """
        scores: dict[str, float] = {}
        rows: dict[str, dict[str, Any]] = {}
        for signal_rows, key in ((semantic_rows, "_semantic"), (lexical_rows, "_lexical")):
            for rank, row in enumerate(signal_rows, start=1):
                chunk_id = row["chunk_id"]
                scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank)
                if chunk_id not in rows:
                    rows[chunk_id] = dict(row)
                value = row.get("distance") if key == "_semantic" else row.get("rank")
                if key == "_semantic" and value is not None:
                    rows[chunk_id][key] = 1.0 - float(value)  # cosine similarity
                elif value is not None:
                    rows[chunk_id][key] = float(value)
        max_score = 2.0 / (RRF_K + 1)
        ordered = sorted(
            rows.values(),
            key=lambda r: (
                -scores[r["chunk_id"]],
                r.get("_semantic") is None,
                -(r.get("_semantic") or 0.0),
                r["ordinal"],
            ),
        )
        return [(row, scores[row["chunk_id"]] / max_score) for row in ordered]

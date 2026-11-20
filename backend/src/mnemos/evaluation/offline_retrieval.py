"""Offline retrieval evaluation (Stage 2, Phase 4A provider-independent work).

Runs the REAL chunking + REAL local embeddings + the SAME RRF fusion code
against an in-memory store, producing actual retrieval-quality measurements
without Supabase or OpenRouter credentials.

Honest scope:
- Evaluates the ranking/fusion ALGORITHM and chunking granularity.
- Lexical signal is a documented token-overlap approximation of PostgreSQL
  FTS (websearch_to_tsquery + ts_rank); it is NOT identical to the live SQL
  function. Live-DB retrieval evaluation remains a separate, blocked step.
- Ground truth: all chunks of the case's relevant documents (defined in
  corpus.py BEFORE any run; never adjusted afterwards).

Run: uv run python -m mnemos.evaluation.offline_retrieval --report ../offline_retrieval_report.md
"""

from __future__ import annotations

import argparse
import json
import math
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict

from mnemos.evaluation.corpus import DATASET_VERSION, DOCUMENTS, eval_cases
from mnemos.evaluation.metrics import aggregate, retrieval_metrics
from mnemos.integrations.embeddings import LocalEmbedder
from mnemos.services.chunking import ChunkingConfig, chunk_text
from mnemos.services.retrieval_service import RetrievalService

_TOKEN = re.compile(r"[a-z0-9]+")


class IndexedRow(TypedDict):
    chunk_id: str
    content: str
    ordinal: int
    vector: list[float]
    doc_id: str


def _tokens(text: str) -> set[str]:
    return set(_TOKEN.findall(text.lower()))


def _lexical_score(query: str, content: str) -> float:
    """Token-overlap approximation of FTS ranking (documented deviation)."""
    q = _tokens(query)
    if not q:
        return 0.0
    c = _tokens(content)
    overlap = len(q & c)
    if overlap == 0:
        return 0.0
    return overlap / math.sqrt(len(q) * max(1, len(c)))


def run(report_path: Path, k: int = 5) -> dict[str, object]:
    embedder = LocalEmbedder()
    cfg = ChunkingConfig()

    # Build the indexed corpus with the real pipeline.
    rows: list[IndexedRow] = []
    doc_chunk_ids: dict[str, list[str]] = {}
    for doc in DOCUMENTS:
        drafts = chunk_text(doc.text, config=cfg)
        vectors = embedder.embed([d.content for d in drafts])
        ids = []
        for draft, vector in zip(drafts, vectors, strict=True):
            chunk_id = f"{doc.doc_id}:{draft.ordinal}"
            ids.append(chunk_id)
            rows.append(
                {
                    "chunk_id": chunk_id,
                    "content": draft.content,
                    "ordinal": draft.ordinal,
                    "vector": vector,
                    "doc_id": doc.doc_id,
                }
            )
        doc_chunk_ids[doc.doc_id] = ids

    def dot(a: list[float], b: list[float]) -> float:
        return sum(x * y for x, y in zip(a, b, strict=True))

    per_case = []
    all_metrics = []
    for case in eval_cases("eval"):
        relevant = {cid for d in case.relevant_doc_ids for cid in doc_chunk_ids.get(d, [])}
        if not relevant:
            continue  # unanswerable cases have no retrieval ground truth
        query_vector = embedder.embed([case.question])[0]

        semantic_candidates: list[dict[str, Any]] = [
            {
                "chunk_id": r["chunk_id"],
                "distance": 1.0 - dot(query_vector, r["vector"]),
                "ordinal": r["ordinal"],
            }
            for r in rows
        ]
        semantic = sorted(semantic_candidates, key=lambda r: float(r["distance"]))[:20]
        lexical_candidates: list[dict[str, Any]] = [
            {
                "chunk_id": r["chunk_id"],
                "rank": _lexical_score(case.question, r["content"]),
                "ordinal": r["ordinal"],
            }
            for r in rows
            if _lexical_score(case.question, r["content"]) > 0
        ]
        lexical = sorted(lexical_candidates, key=lambda r: -float(r["rank"]))[:20]

        fused = RetrievalService._fuse(semantic, lexical)  # same production code
        ranked = [row["chunk_id"] for row, score in fused if score >= 0.30][:k]
        m = retrieval_metrics(ranked, relevant, k)
        all_metrics.append(m)
        per_case.append(
            {
                "case_id": case.case_id,
                "category": case.category,
                "question": case.question,
                "relevant_chunks": sorted(relevant),
                "ranked_chunks": ranked,
                "recall_at_k": m.recall_at_k,
                "precision_at_k": m.precision_at_k,
                "mrr": m.mrr,
                "ndcg_at_k": m.ndcg_at_k,
            }
        )

    agg = aggregate(all_metrics)
    blocked = [
        "Live-DB retrieval evaluation (needs Supabase credentials)",
        "Generation/verification/memory evaluation (needs OpenRouter key)",
    ]
    result: dict[str, object] = {
        "dataset_version": DATASET_VERSION,
        "executed_at": datetime.now(UTC).isoformat(),
        "mode": "offline: real local embeddings + production RRF; in-memory store",
        "lexical_note": "token-overlap approximation of PostgreSQL FTS (not identical)",
        "embedding_model": embedder.model_id,
        "chunking": cfg.as_dict(),
        "k": k,
        "relevance_floor": 0.30,
        "aggregate": agg,
        "per_case": per_case,
        "blocked": blocked,
    }

    lines = [
        "# Offline Retrieval Evaluation Report",
        "",
        f"- Dataset: {DATASET_VERSION} · executed {result['executed_at']}",
        f"- Mode: {result['mode']}",
        f"- Lexical signal: {result['lexical_note']}",
        f"- Embedding model: {embedder.model_id} · k={k} · floor=0.30",
        "",
        "## Aggregate (actual measurements)",
        "",
        "| Metric | Value |",
        "|---|---|",
    ]
    for name, value in agg.items():
        lines.append(f"| {name} | {value:.4f} |")
    lines += [
        "",
        "## Per-case",
        "",
        "| Case | Category | Recall@K | MRR | nDCG@K |",
        "|---|---|---|---|---|",
    ]
    for c in per_case:
        lines.append(
            f"| {c['case_id']} | {c['category']} | {c['recall_at_k']:.3f} "
            f"| {c['mrr']:.3f} | {c['ndcg_at_k']:.3f} |"
        )
    lines += [
        "",
        "## Blocked (credentials required)",
        "",
        *[f"- {b}" for b in blocked],
        "",
        "This report evaluates the ranking algorithm offline. It is NOT a",
        "live-database or end-to-end model evaluation; those remain blocked",
        "until Supabase/OpenRouter credentials are provided.",
    ]
    report_path.write_text("\n".join(lines), encoding="utf-8")
    report_path.with_suffix(".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Offline retrieval evaluation complete: {report_path}")
    print(json.dumps(agg, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=Path("offline_retrieval_report.md"))
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    run(args.report, args.k)

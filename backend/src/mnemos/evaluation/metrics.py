"""Retrieval quality evaluation (Phase 3A A.8, Phase 4C metrics).

Ground truth is defined BEFORE running (evaluation/corpus.py). Metrics are
computed from actual retrieval results — never adjusted after seeing them.
This module is pure computation; the runner wires it to a live stack.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievalMetrics:
    recall_at_k: float
    precision_at_k: float
    mrr: float
    ndcg_at_k: float
    k: int


def retrieval_metrics(ranked_ids: list[str], relevant_ids: set[str], k: int) -> RetrievalMetrics:
    """Standard IR metrics over one query's ranked chunk ids.

    recall@k    = |top-k ∩ relevant| / |relevant|
    precision@k = |top-k ∩ relevant| / k
    mrr         = 1 / rank of first relevant (0 if none)
    ndcg@k      = DCG@k / IDCG@k with binary relevance
    """
    if k <= 0:
        raise ValueError("k must be positive")
    top = ranked_ids[:k]
    hits = [chunk_id in relevant_ids for chunk_id in top]
    retrieved_relevant = sum(hits)
    recall = retrieved_relevant / len(relevant_ids) if relevant_ids else 0.0
    precision = retrieved_relevant / k
    rr = 0.0
    for rank, chunk_id in enumerate(ranked_ids, start=1):
        if chunk_id in relevant_ids:
            rr = 1.0 / rank
            break
    dcg = sum(hit / math.log2(rank + 1) for rank, hit in enumerate(hits, start=1))
    ideal_hits = min(len(relevant_ids), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    ndcg = dcg / idcg if idcg > 0 else 0.0
    return RetrievalMetrics(
        recall_at_k=recall, precision_at_k=precision, mrr=rr, ndcg_at_k=ndcg, k=k
    )


def aggregate(metrics: list[RetrievalMetrics]) -> dict[str, float]:
    if not metrics:
        return {"recall_at_k": 0.0, "precision_at_k": 0.0, "mrr": 0.0, "ndcg_at_k": 0.0}
    n = len(metrics)
    return {
        "recall_at_k": sum(m.recall_at_k for m in metrics) / n,
        "precision_at_k": sum(m.precision_at_k for m in metrics) / n,
        "mrr": sum(m.mrr for m in metrics) / n,
        "ndcg_at_k": sum(m.ndcg_at_k for m in metrics) / n,
    }

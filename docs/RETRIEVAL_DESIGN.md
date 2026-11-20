# RETRIEVAL_DESIGN.md — Hybrid Retrieval (Phase 3A)

## Pipeline

```
query → validate/scope → embed (local MiniLM, 384-d)
      → semantic: match_chunks (pgvector cosine, HNSW)
      → lexical:  lexical_chunks (PostgreSQL FTS, GIN tsvector)
      → RRF fusion → relevance floor → bounded results + evidence refs
```

Both SQL functions are `SECURITY INVOKER`: RLS applies to function calls, so
workspace isolation holds even if a caller passes a foreign workspace id.
The service additionally checks workspace visibility before querying.

## Fusion: Reciprocal Rank Fusion (ADR-013)

```
score(d) = Σ_signals 1 / (k + rank_signal(d)),  k = 60, ranks 1-based
normalized = score(d) / (2 / (k + 1))   ∈ [0, 1]
```

- Each signal contributes its top-20 candidates.
- Tie-break: better cosine similarity, then chunk ordinal (deterministic).
- RRF chosen over score addition: semantic distances and ts_rank values are
  not calibrated to each other; rank fusion avoids pretending they are.
- Relevance floor 0.30 (initial; TD-13 tuned by evaluation). A single-signal
  rank-1 hit scores 0.5; weak tail candidates fall below the floor and are
  dropped with an explicit `empty_reason`.

## Filters

- Workspace (mandatory, RLS + service).
- `include_superseded` (default false; FR-023/024).
- `source_ids` (post-query, server-side).
- Embedding model id (FR-018: never mix models).
- Hard limit 20; requests above are rejected, not clamped (FR-025).

## Evidence contract

Each result carries the stable `EvidenceReference` (chunk/source/version ids,
exact offsets, honest page/section labels, capture time, status at retrieval).
Scores (`score_semantic`, `score_lexical`) are diagnostic only and are never
presented as evidence of support (FR-027).

## Quality measurement

`evaluation/metrics.py` computes Recall@K, Precision@K, MRR, nDCG@K against
ground truth defined in `evaluation/corpus.py` before any run. The runner
records actual values; nothing is adjusted post-hoc.

## Known limitations

- MiniLM semantic quality is modest; exact identifiers rely on the lexical
  signal (tested: reference-number queries).
- Overlapping chunks can both rank; evaluation counts chunk-level evidence.
- No query rewriting/expansion (deliberate: deterministic, reproducible).

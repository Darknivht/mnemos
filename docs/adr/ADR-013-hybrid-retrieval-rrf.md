# ADR-013 — Hybrid retrieval via Reciprocal Rank Fusion

- **Date:** 2026-11-20
- **Status:** Accepted (Phase 3A)

## Context

FR-020/021 require semantic + lexical retrieval; personal knowledge contains
exact identifiers that semantic-only ranking misses. Score scales differ
(cosine distance vs ts_rank), so naive addition is not a calibrated ranking.

## Decision

RRF with k=60 over the top-20 of each signal, normalized to [0,1]; relevance
floor 0.30; deterministic tie-break (cosine similarity, then ordinal).
Implemented in `RetrievalService._fuse`; SQL signals are RLS-invoker functions.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Weighted score addition | Uncalibrated scales; weights would be arbitrary without tuning data |
| CombSUM/CombMNZ | Same calibration problem |
| Learned reranker | Extra model dependency/cost; premature for prototype scale |
| Semantic only | Fails exact-name/date/reference queries (directive A.4) |

## Consequences

- Rank-based fusion is robust to scale differences and reproducible.
- k=60 is the standard RRF default; floor/limit are configuration, tuned by
  the documented evaluation (TD-13/14), never adjusted to flatter results.

## Verification

12 retrieval unit tests (fusion order, floor, bounds, scoping, determinism,
evidence contract); integration tests exercise the real SQL functions.

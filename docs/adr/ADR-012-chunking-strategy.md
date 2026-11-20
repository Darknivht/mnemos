# ADR-012 — Chunking: paragraph-aware bounded windows with overlap

- **Date:** 2026-11-20
- **Status:** Accepted (Phase 2C); parameters subject to Phase 4C measurement

## Context

FR-015 requires size-bounded chunking with overlap preferring paragraph and
sentence boundaries; TD-12 defers final values to measurement. Chunks must
keep exact offsets (SC-2) and stay deterministic (NFR-007).

## Decision

`paragraph-window-v1`:
- Split text on paragraph breaks; oversized paragraphs split at sentence
  ends (≥ half-window preferred), hard-split as last resort.
- Accumulate paragraphs into windows ≤ `chunk_size` characters; emit, then
  start the next window `overlap` characters back inside the previous tail.
- Defaults: **1200 chars (~300 tokens), 200 chars overlap** — rationale:
  MiniLM's effective input is ~256 word-pieces; 1200 chars keeps most chunks
  within it while preserving paragraph context; 200 chars (~15%) overlap
  protects boundary-crossing facts. Values are configuration, recorded per
  source in `processing_config`; final tuning happens in evaluation (TD-12).
- Every chunk: exact `[start,end)` offsets, sha256, ordinal, page/section
  label resolved from extraction spans, chunking method name.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Fixed token windows (tiktoken) | Extra dependency + tokenizer/model coupling; character bounds are deterministic and model-agnostic; token proxy documented |
| Pure semantic chunking (embedding-driven splits) | Non-deterministic cost/behaviour; premature for a prototype; revisit if evaluation shows boundary failures |
| No overlap | Boundary-crossing facts lost; overlap is cheap at this corpus scale |

## Consequences

- Offset reconstruction invariant holds by construction and is unit-tested.
- Overlap means adjacent chunks share text — retrieval dedup/ranking handles
  this (Phase 3A); evaluation counts evidence at chunk granularity.

## Verification

12 chunking unit tests pass (bounds, overlap, sentence preference,
determinism, page labels, config validation, offset reconstruction).

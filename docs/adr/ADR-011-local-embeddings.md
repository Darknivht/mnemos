# ADR-011 — Local embeddings (all-MiniLM-L6-v2), not OpenRouter

- **Date:** 2026-11-20
- **Status:** Accepted (Phase 2C); model verified locally. Runtime superseded by
  [ADR-016](ADR-016-onnx-embeddings-runtime.md) (ONNX instead of torch; same model,
  same vectors).

## Context

Directive C.4: OpenRouter is the approved inference gateway, but embedding
availability must be verified — do not send embedding requests to an
incompatible chat-completion endpoint. TD-03 proposed a local
sentence-transformer model; NFR-002 requires CPU-only operation.

## Decision

- **Model:** `sentence-transformers/all-MiniLM-L6-v2`, run locally via
  `sentence-transformers` 5.x (torch CPU). **Verified on this machine:
  384 dimensions, unit-normalized outputs** (test_embeddings_real.py).
- **Why not OpenRouter:** its documented API is OpenAI-compatible
  chat/completions routing; it does not expose this embedding model as an
  embeddings endpoint. Using it would violate the directive's compatibility
  rule. A future hosted embedder can be added behind the same `Embedder`
  protocol with a recorded decision.
- **Adapter:** `integrations/embeddings.py` — `Embedder` protocol,
  `LocalEmbedder` (lazy thread-safe load, batch 32, input validation,
  dimension validation, typed `EmbeddingError`), `HashEmbedder` (test-only
  deterministic stand-in, never production).
- **Identity:** model id + dimensions stored per vector (FR-017); searches
  filter by model id (FR-018). Vector column fixed at 384 (ADR-010).
- **Cost/privacy:** zero per-call cost; corpus text never leaves the machine
  for embedding (only generation/verification passages go to OpenRouter).

## Alternatives considered

| Alternative | Why not |
|---|---|
| OpenRouter /v1/embeddings | Not a supported endpoint for this model; directive forbids incompatible calls |
| OpenAI/Voyage hosted embeddings | Per-call cost, network dependency, extra provider key; local model suffices for a personal corpus |
| Larger local model (e5-base, bge) | 768-d, slower on CPU; MiniLM is the standard small-corpus baseline; upgrade path documented (new migration + reindex) |

## Consequences

- First model load downloads ~90 MB weights (cached); CI excludes slow tests.
- Semantic quality is modest — retrieval evaluation (Phase 3A/4C) will measure
  it honestly rather than assume it.
- Model change procedure: new migration (dimensions), reindex all chunks,
  record config; old vectors never mixed.

## Verification

Real-model tests pass locally (dimensions, normalization, sanity similarity,
full pipeline provenance). Pipeline mechanics tested with HashEmbedder fakes.

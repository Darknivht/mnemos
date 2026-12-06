# ADR-016 — ONNX Runtime (fastembed) for local embeddings

- **Date:** 2026-12-06
- **Status:** Accepted; measured locally (memory + vector parity)

## Context

ADR-011 chose `sentence-transformers` 5.x (torch CPU) for local
`sentence-transformers/all-MiniLM-L6-v2` embeddings. That stack peaks at
**571 MB RSS** for 32 short texts on this machine before FastAPI or Supabase
load, which cannot fit a 512 MB free-tier container (Render free web service,
`render.yaml`). The embedding model itself is ~90 MB; most of the cost is the
torch runtime.

## Decision

- Run the **same model weights** through **ONNX Runtime** via `fastembed`
  (`TextEmbedding("sentence-transformers/all-MiniLM-L6-v2")`).
- Keep the adapter contract unchanged: `Embedder` protocol, `LocalEmbedder`,
  `EMBEDDING_MODEL_ID`, `EMBEDDING_DIMENSIONS = 384`, typed `EmbeddingError`,
  dimension checks (FR-017/FR-018).
- Re-normalize outputs in the adapter so the unit-vector guarantee does not
  depend on a runtime default (fastembed already normalizes this model).
- Pre-download the ONNX weights at image build time via
  `FASTEMBED_CACHE_PATH` (`deploy/huggingface/Dockerfile`,
  `deploy/render/Dockerfile`).

## Evidence (this machine, 32 texts, real model)

| Runtime | Peak RSS | 384-d output |
|---|---|---|
| torch + sentence-transformers | 571 MB | reference |
| ONNX Runtime + fastembed | **253 MB** | identical |

Vector parity per text: cosine **1.000000**, maximum element difference
**0.000000**. Stored vectors therefore remain compatible; no reindex or
migration is needed.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep torch, use a bigger free host | Works, but forfeits the 512 MB option and the 2+ GB image; ONNX is a strict improvement for this workload |
| Hosted embeddings API | Per-call cost, network dependency, changes ADR-011's privacy/cost properties |
| Quantized ONNX model | Lower memory again, but changes the weights → vectors would no longer match stored data without reindex |
| Different model (e5, bge) | 768-d; needs a migration and reindex; not required to fix memory |

## Consequences

- `fastembed` 0.9 replaces `sentence-transformers`; the lockfile drops torch and
  all CUDA/NVIDIA wheels (much smaller image, faster builds).
- 512 MB is still tight once FastAPI + Supabase are loaded; ONNX makes it
  plausible, not guaranteed. Measure on the host before claiming it fits.
- The adapter interface stays the same, so a future provider swap is unaffected.
- Slow tests still cover dimensions, normalization, sanity similarity and full
  pipeline provenance with the real ONNX model.

## Verification

- Memory and parity measured on 2026-12-06 (scripts kept outside the repository).
- `test_embeddings_real.py` (marked `slow`) passes with the ONNX runtime.
- `ruff`, `mypy` (strict) and the default test suite pass.

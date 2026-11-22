# EVALUATION_RESULTS.md — First Live MNEMOS vs Conventional RAG Run

**Executed:** 2026-11-22 · git `31f8623` · dataset `mnemos-eval-v1` (8 eval cases)
**Model:** `baidu/ernie-5.5-flash-preview:free` (OpenRouter free tier)
**Embeddings:** local `all-MiniLM-L6-v2` (384-d) · **Retrieval:** RRF(k=60), floor 0.30, k=5
**Raw data:** `evaluation_report.json` (per-case + aggregate, actual usage)

> These are REAL measured results, reported as observed including failures.
> They are strongly confounded by the free preview model (see Limitations).
> No favourable conclusion is claimed.

## Aggregate (actual)

| Metric | MNEMOS | Baseline RAG |
|---|---|---|
| Answer accuracy | 0.333 | 0.500 |
| Behaviour accuracy | 0.500 | 0.375 |
| Attribution precision | 0.250 | 0.000 |
| Evidence coverage | 0.458 | 0.000 |
| Appropriate abstention | 1.000 | 0.000 |
| False abstention rate | 0.167 | 0.000 |
| Conflict detection recall | 0.000 | 0.000 |
| Update correctness | 1.000 | 1.000 |
| Latency median (ms) | 15265 | 6111 |
| Latency p95 (ms) | 44398 | 22936 |
| Model calls | 7 | 6 |
| Prompt tokens | 3876 | 1466 |
| Completion tokens | 4597 | 557 |

Retrieval quality (MNEMOS, ground-truth chunks): recall@5 **0.75**, precision@5 **0.20**,
MRR **0.833**, nDCG@5 **0.769**.

## What the results actually show

**MNEMOS's distinguishing behaviours worked where the model cooperated:**
- Appropriate abstention **1.0** vs baseline **0.0** — MNEMOS refused both
  unanswerable questions; the baseline answered them (hallucination risk).
- Attribution precision **0.25** and evidence coverage **0.46** vs **0.0/0.0** —
  the baseline produces no claim-level evidence at all (by design).
- Update correctness **1.0** for both — the revised deadline was returned current.
- direct-03 and revised-01: fully supported, correct, attribution 1.0.

**Where MNEMOS underperformed (honest negative findings):**
- Answer accuracy **lower** than baseline (0.333 vs 0.5). Causes visible per-case:
  - direct-01: false abstention (model declined an answerable question).
  - direct-02: retrieval returned nothing met the floor (0 model calls) — a
    retrieval/lexical gap for the reference-number query in this run.
  - multi-01 & conflict-01: model produced claims but verification failed
    (rate limit / invalid schema), so they scored unsupported/unverified.
- Conflict detection recall **0.0** — the conflict case's verification call was
  rate-limited/invalid, so no conflict was reported. NOT evidence the design
  cannot detect conflicts; the verification step did not complete.
- Higher latency and token cost (verification + claim decomposition) — the
  expected trade-off, here worsened by free-tier throttling and retries.

## Dominant confounder: the model

`baidu/ernie-5.5-flash-preview:free` is a free preview model with:
- Aggressive rate limits → several calls returned 429 (recorded as errors).
- Unreliable structured-output adherence → `InvalidModelOutput` on verification.
This violates the capability assumption in ADR-004 (structured output must be
verified per model). The architecture behaved correctly under failure (explicit
error/unverified statuses, no fabricated success), but the model choice prevents
a fair measure of the design's true capability.

## Required next step for a valid comparison

Re-run with a model that reliably supports JSON-schema structured output and has
adequate rate limits (e.g. a paid `openai/gpt-4o-mini` or
`google/gemini-2.0-flash-001`), keeping everything else identical. The runner,
dataset, scoring and baseline are unchanged and reproducible:
```
uv run python -m mnemos.evaluation.runner --report ../evaluation_report.json --k 5
```

## Reproducibility record
Dataset version, git rev, model id, embedding model, chunking + retrieval config,
workspace id, per-case outcomes and actual token usage are all in
`evaluation_report.json`. Cost is not fabricated (pricing not stored); tokens are
measured. Small dataset (8 cases) — no broad generalization is warranted.

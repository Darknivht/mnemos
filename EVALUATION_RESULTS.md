# EVALUATION_RESULTS.md — MNEMOS vs Conventional RAG (Live Runs)

Two live runs on the same dataset (`mnemos-eval-v1`, 8 eval cases), same corpus,
same retrieval config, same model within each run. Raw per-case data:
`evaluation_report.json` (run 1) and `evaluation_report_google.json` (run 2).

---

## Run 2 — VALID COMPARISON (2026-11-22, Google AI Studio)

**Model:** `gemini-3.1-flash-lite` (both systems) · provider `google` (ADR-015)
**Embeddings:** local `all-MiniLM-L6-v2` · **Retrieval:** RRF(k=60), floor 0.30, k=5
All 16 asks completed (8 per system, no provider failures).

| Metric | MNEMOS | Baseline RAG |
|---|---|---|
| Answer accuracy | **0.667** | 0.500 |
| Behaviour accuracy | **0.750** | 0.375 |
| Attribution precision | **0.563** | 0.000 |
| Evidence coverage | **0.625** | 0.000 |
| Appropriate abstention | **1.000** | 0.000 |
| False abstention rate | 0.167 | 0.000 |
| Conflict detection recall | **1.000** | 0.000 |
| Update correctness | 1.000 | 1.000 |
| Latency median (ms) | 12027 | 9649 |
| Latency p95 (ms) | 13375 | 17009 |
| Model calls | 8 | 8 |
| Prompt tokens | 5017 | 2033 |
| Completion tokens | 815 | 152 |

Retrieval quality (ground-truth chunks): recall@5 0.75 · precision@5 0.20 ·
MRR 0.833 · nDCG@5 0.769.

### Findings (as observed)

**MNEMOS advantages measured:**
- **Abstention:** refused both unanswerable questions; the baseline answered
  both (unsupported assertions). Appropriate abstention 1.0 vs 0.0.
- **Conflict handling:** reported the conflicting defence dates with both
  sources (recall 1.0); the baseline silently picked one.
- **Attribution:** every answered claim carries verification-established
  evidence (precision 0.563, coverage 0.625); baseline has none by design.
- **Answer accuracy:** 0.667 vs 0.500 on this set.
- **Revision:** both returned the current deadline (update correctness 1.0) —
  note the baseline benefits from the same supersession-filtered retrieval;
  the difference is MNEMOS also preserves and exposes the history.

**MNEMOS failures (honest negatives):**
- **direct-01 false abstention:** declined an answerable question
  ("Who is the course coordinator?") — 1 of 6 answerable cases (0.167).
- **multi-01 incomplete:** claims were attributed (attr 1.0) but the combined
  answer missed a required criterion (portal + coordinator across passages).
- **Cost/latency trade-off:** ~2.5× prompt tokens and ~5× completion tokens;
  median latency +2.4s (verification call). p95 was actually lower than the
  baseline's (13.4s vs 17.0s) in this run.

### Scope limits
8 cases, one small synthetic corpus, one model. These results demonstrate the
mechanisms work and quantify trade-offs on this set; they do NOT support broad
generalizations. Per-case reporting is preserved precisely because aggregates
can conceal scenario failures.

---

## Run 1 — CONFOUNDED, RETAINED FOR HONESTY (2026-11-22, OpenRouter free tier)

**Model:** `baidu/ernie-5.5-flash-preview:free`. Rate limits (429) and
schema-invalid outputs aborted several verification/generation calls.
MNEMOS answer accuracy 0.333 vs baseline 0.5; abstention 1.0 vs 0.0;
conflict recall 0.0 (verification never completed). The architecture degraded
honestly (explicit error/unverified, no fabricated success) but the model could
not reliably execute the design. Full data: `evaluation_report.json`.
This run motivated ADR-015 (provider configurability) and is reported as a
provider-capability finding, not an architecture finding.

---

## Reproducibility

Both reports record: dataset version, git rev, timestamp, provider + model id,
embedding model, chunking/retrieval config, workspace id, per-case outcomes,
actual token usage. Re-run:
```
uv run python -m mnemos.evaluation.runner --report ../evaluation_report_google.json --k 5
```
Cost: Google free tier (no charge); tokens measured, pricing not fabricated.

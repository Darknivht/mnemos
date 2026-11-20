# EVALUATION_PROTOCOL.md — MNEMOS vs Conventional RAG (Phase 4C)

## Status

**Protocol and tooling implemented; live evaluation NOT yet executed** —
requires a Supabase project and a configured OpenRouter model (credentials
absent on the development machine). No results are claimed in advance.

## Design

- **Systems**: (A) MNEMOS integrated workflow (retrieval → grounded claim
  generation → separate verification → rule-based status); (B) conventional
  RAG baseline (same corpus, retrieval, model, settings; plain generation;
  **no** verification, **no** revision-aware instructions).
- **Fairness**: identical corpus, questions, access scope, embedding model,
  chunking, retrieval parameters, generation model and settings. The baseline
  is not weakened; differences are exactly the two components under test.
- **Ablation note**: a verification-only ablation is feasible by disabling
  revision filtering, but is deferred to avoid an unreliable experimental
  design; the primary comparison is A vs B (C.7).

## Dataset

`backend/src/mnemos/evaluation/corpus.py` — `mnemos-eval-v1`, synthetic only.
5 documents, 8 eval cases + 1 dev case across all five scenarios (direct,
multi-passage, revised, conflict, unanswerable). Ground truth defined before
runs; expected answers never enter runtime prompts. See EVALUATION_DATASET.md.

## Controlled revision

The runner ingests syllabus v1 and v2, then explicitly supersedes v1's
deadline chunk with v2's (real revision_link + status), so the "revised"
scenario tests genuine revision-aware retrieval.

## Metrics (defined before evaluation)

| Metric | Definition |
|---|---|
| Answer accuracy | fraction of answerable cases meeting predefined criteria |
| Behaviour accuracy | fraction of cases with the expected behaviour (answer/abstain/conflict/current) |
| Attribution precision | supported-or-partial cited claims / cited claims |
| Evidence coverage | claims with valid refs / all claims |
| Appropriate abstention | abstentions on unanswerable / unanswerable |
| False abstention | abstentions on answerable / answerable |
| Conflict detection recall | conflicts reported / known conflicts |
| Update correctness | revised cases using current value / revised cases |
| Retrieval | Recall@K, Precision@K, MRR, nDCG@K (ground-truth chunks) |
| Latency | median + p95 query-to-response ms |
| Usage | actual model calls + prompt/completion tokens from traces |

Scoring is deterministic (criteria/behaviour checks), auditable, and separates
whole-answer correctness from claim-level attribution (C.6). Cost is NOT
fabricated: token counts are recorded; pricing must be supplied at run time.

## Reproducibility record

Each report includes: dataset version, git rev, execution timestamp,
generation model id, embedding model, chunking config, retrieval parameters,
workspace id, per-case scores, aggregate metrics, actual usage.

## Running

```powershell
# prerequisites: Supabase project + migrations applied; .env with
# SUPABASE_URL/ANON_KEY/SERVICE_KEY, OPENROUTER_API_KEY, OPENROUTER_MODEL_DEFAULT
cd backend
uv run python -m mnemos.evaluation.runner --report ../evaluation_report.json --k 5
```

The runner provisions a throwaway evaluation user, ingests the corpus, applies
the revision, runs both systems on identical cases, writes the report, and
deletes the user. It refuses to run without credentials (no fabricated data).

## Honest reporting

Results are reported as observed, including failures and the additional
latency/cost of verification. A multi-agent workflow that adds complexity
without measurable benefit is a valid finding and will be reported as such.

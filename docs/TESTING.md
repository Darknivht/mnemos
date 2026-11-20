# TESTING.md — MNEMOS Test Strategy & Results (Phase 7B)

## Layers
| Layer | Tool | Location | Runs |
|---|---|---|---|
| Unit (backend) | pytest | backend/tests/unit | every commit (offline) |
| API (backend) | pytest + TestClient | backend/tests/api | every commit (offline) |
| Integration (DB/RLS/storage/E2E) | pytest | backend/tests/integration | `-m integration` (needs Supabase) |
| Real-model | pytest (slow) | test_embeddings_real | `-m slow` (loads local model) |
| Frontend component | Vitest + Testing Library | frontend/src/**/*.test.tsx | every commit |
| Static analysis | ruff, mypy strict, eslint, tsc strict | — | every commit |
| Evaluation | python -m mnemos.evaluation.* | backend/src/mnemos/evaluation | offline retrieval now; full runner needs creds |

## Commands (tested)
```bash
cd backend
uv run pytest -q                 # 206 passed (offline)
uv run pytest -m slow            # real local embedding tests
uv run pytest -m integration     # SKIP without Supabase (stated reasons)
uv run ruff check . && uv run mypy
cd ../frontend
npm run test                     # 53 passed
npm run lint && npm run typecheck && npm run build
```

## Actual results (this milestone)
- Backend offline: **206 passed**, 0 failed.
- Backend integration: **28 written, all SKIP** (no Docker/credentials) — never fake-passed.
- Real-model: 4 passed (384-d, normalization, similarity sanity, pipeline provenance).
- Frontend: **53 passed**, 0 failed; production build succeeds.
- Offline retrieval evaluation: recall@5 **1.0**, MRR **1.0**, nDCG@5 **0.987**,
  precision@5 **0.267** (small corpus; precision limited by k vs relevant count).
  See offline_retrieval_report.md. Lexical signal is a documented FTS approximation.

## End-to-end journeys (integration suite, BLOCKED on credentials)
Written in tests/integration/test_e2e_lifecycle.py + test_rls_isolation.py +
test_knowledge_pipeline.py covering: new user, ingestion, retrieval, verification,
correction/revision, conflict, orchestration, direct specialist, cross-user denial.
They execute against a real stack when `MNEMOS_TEST_SUPABASE=1` + keys are set.

## What is NOT claimed
- No live-provider or production verification has occurred.
- No empirical MNEMOS-vs-RAG answer-quality comparison yet (needs live model).
- Coverage percentages are not chased; tests target meaningful behaviour.

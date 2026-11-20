# COMPLETION_AUDIT.md — MNEMOS Repository Reconciliation (Stage 0)

Date: 2026-11-20. Method: direct inspection + re-run of every suite against the
actual working tree (commit `9202c39` + this stage). No prior AI completion
report was trusted as evidence.

## 1. Reported baseline vs ACTUAL baseline

The master prompt cites a baseline (442 backend tests, 221 migration/RLS checks,
10 migrations, 63 backend files, 35 routes). **That baseline does not describe
this repository.** Re-run results:

| Item | Prompt-reported | ACTUAL (verified now) |
|---|---|---|
| Backend unit/API tests | 442 passed | **194 passed** |
| Integration tests (need Supabase) | 221 checks passed | **28 written, ALL SKIP** (no Docker, no credentials) |
| Migrations | 10 | **3** |
| Backend source files | 63 | **51** |
| API paths / operations | 35 routes | **18 paths / 24 operations** |
| Frontend tests | — | **51 passed** |
| ruff / mypy | passed | **passed** |
| Frontend build | — | **passes** |

Conclusion: the prompt's numbers come from a different/parallel implementation
state. This audit uses ONLY the actual tree. Nothing is claimed verified that
was not re-run here.

## 2. "Confirmed incomplete" list — re-checked against real code

| Prompt claim | Actual status in THIS tree |
|---|---|
| Phase 4A evaluation not completed | **TRUE** — runner + dataset + scoring exist; NO live results (no credentials). |
| No RAG comparison results | **TRUE** — blocked on live model + DB. |
| No live model / embedding provider calls | **PARTLY TRUE** — local embeddings ARE real & verified (4 slow tests). Live OpenRouter NOT verified (no key). |
| Frontend has no conversation client | **FALSE** — `chatApi.ts` + `ConversationsPage` wired to `/ask`, `/conversations`. |
| Frontend has no retrieval client | **TRUE (gap)** — no standalone retrieval inspector; retrieval only implicit via `/ask`. |
| Frontend has no memory client | **PARTLY TRUE** — correction + conflicts wired; **no memory listing / revision-history UI**; backend has `/chunks/{id}/history` but no listing endpoint. |
| Frontend has no agent client | **FALSE** — agents directory + direct mode wired. |
| `EvidencePanel` exported but unused | **FALSE** — no `EvidencePanel` exists; `AnswerPanel` exists AND is consumed. |
| Outdated disabled messaging state | **PARTLY TRUE** — `MessageComposer`/`ConversationSurface` carry an `executionAvailable=false` default note; the live `ConversationsPage` uses its own composer, so the stale note is dead code to remove. |
| No live Supabase deployment | **TRUE** — no credentials, no Docker. |
| pgvector unconfirmed | **TRUE** — extension in migration, never executed on a live project. |

## 3. Genuine gaps identified (the real backlog)

Backend:
- G1 No execution-trace read API (traces persisted, never exposed) → UI cannot show real delegation.
- G2 No memory listing / revisions listing API.
- G3 No usage/cost aggregation API.
- G4 No readiness endpoint (only liveness `/health`).
- G5 No rate limiting / request-size limits.
- G6 No streaming or real stage-progress channel for long asks.
- G7 Evaluation produces JSON only; no human-readable report artifact.

Frontend:
- G8 No retrieval inspector UI.
- G9 No memory / revision-history UI.
- G10 No execution-trace UI.
- G11 No onboarding for first-time users.
- G12 No notification/toast system for real outcomes.
- G13 Stale disabled-composer dead code.
- G14 No password recovery; no graceful 401/session-expiry handling.
- G15 Settings lacks privacy/data disclosure + model status.

Ops/Docs:
- G16 No container/deploy config; CI lacks secret scan + migration gate.
- G17 Missing ops runbooks (monitoring, backup, troubleshooting, incident, model config, production env).
- G18 No final software completion report / release-candidate record.

## 4. Verification levels used throughout

Implemented → Unit-tested → Integration-tested → E2E-tested → Live-provider
verified → Production-deployed → Production-verified. Each backlog item is
tracked at its TRUE level in PHASE_STATUS.md. Live-provider and production
levels remain BLOCKED on credentials (Section 5).

## 5. External blockers (unchanged, honest)

- Supabase project credentials: absent → DB/RLS/storage/pgvector live checks BLOCKED.
- OpenRouter API key + model id: absent → live inference BLOCKED.
- Docker: absent → local Supabase stack cannot start.
Exact enablement steps: docs/SUPABASE.md §8a, docs/OPENROUTER.md, docs/EVALUATION_PROTOCOL.md.

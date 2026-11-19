# TRACKER.md — MNEMOS Project Tracker

Persistent status record. Items are marked complete **only** when acceptance criteria are
verified. Updated at every task boundary.

- **Current phase:** 0 — Environment and Engineering Foundation — **COMPLETE**
- **Current task:** Awaiting owner approval to begin Phase 1
- **Last updated:** 2026-11-19

## Phase 0 checklist

| # | Task | Acceptance criteria | Status |
|---|---|---|---|
| 0.1 | Inspect repository, environment, documents | Inspection report produced; existing files preserved | ✅ done |
| 0.2 | Initialize Git | Repo on `main`; no user work overwritten | ✅ done |
| 0.3 | Select + document stack | ADR-001…006 accepted; versions pinned | ✅ done |
| 0.4 | Backend foundation | uv project, Python 3.12.7, config validation, /health | ✅ done |
| 0.5 | Frontend foundation | Vite+React+TS strict, config validation, status page | ✅ done |
| 0.6 | Supabase foundation | CLI project initialized; migration/RLS/storage strategy documented; **no schema created** | ✅ done |
| 0.7 | OpenRouter foundation | Config schema + docs only; no adapter code, no paid calls | ✅ done |
| 0.8 | Environment templates | `.env.example` (root + frontend); secrets git-ignored | ✅ done |
| 0.9 | Control documents | README, AGENTS, RULES, ARCHITECTURE, REQUIREMENTS, DECISIONS, TRACKER, CHANGELOG, CONTRIBUTING | ✅ done |
| 0.10 | Quality tooling | ruff+mypy strict; eslint+prettier+tsc strict; all passing | ✅ done |
| 0.11 | Testing foundation | 25 backend tests + 13 frontend tests, all passing (real assertions, no fakes) | ✅ done |
| 0.12 | CI | GitHub Actions workflow: lint→types→tests→build both stacks | ✅ created (remote run pending push) |
| 0.13 | Verify checks | `scripts/check.ps1` full pass; secret-exclusion verified | ✅ done (see verification log) |
| 0.14 | Git checkpoint | Reviewed diff; scoped conventional commits | ✅ done (8 commits, see below) |
| 0.15 | Completion report | Sections A–L delivered to owner | ✅ done |

## Git checkpoint (Phase 0, branch `main`)

| Hash | Commit |
|---|---|
| `b70653e` | chore: initialize repository with secret-safe ignore rules |
| `210dc51` | docs: track authoritative academic documents read-only |
| `7db5dc9` | docs: establish architecture, requirements and engineering rules |
| `0778a74` | docs: track MAAUN undergraduate project guide (authoritative PDF) |
| `2e11532` | build: establish Python 3.12 FastAPI backend foundation |
| `0afe0dc` | build: establish React 19 + TypeScript Vite frontend foundation |
| `6bd9d12` | build: add Supabase scaffolding, env templates and dev scripts |
| `3598609` | ci: add GitHub Actions quality checks for both stacks |

Working tree clean apart from pre-existing untracked academic artifacts (intentionally
ignored, ADR-005). No remote configured yet — owner action.

## Verification log (actual runs, 2026-11-19)

| Check | Command | Result |
|---|---|---|
| Backend lint | `uv run ruff check .` | ✅ pass (after 2 fixes: import order, test-fixture S105 exemption) |
| Backend format | `uv run ruff format --check .` | ✅ pass |
| Backend types | `uv run mypy` (strict) | ✅ pass, 8 source files |
| Backend tests | `uv run pytest` | ✅ 25 passed (1 initial failure: placeholder-URL policy; fixed by tightening validator, test updated) |
| Frontend lint | `npm run lint` | ✅ pass |
| Frontend format | `npm run format:check` | ✅ pass |
| Frontend types | `npm run typecheck` | ✅ pass |
| Frontend tests | `npm run test` | ✅ 13 passed (2 files) |
| Frontend build | `npm run build` | ✅ pass (224 kB JS / 70 kB gzip) |
| Supabase init | `supabase init` | ✅ config.toml generated, MNEMOS adjustments applied |
| Secret exclusion | `git check-ignore` on .env paths | ✅ verified at checkpoint |

Known non-blocking warning: starlette TestClient deprecation (httpx→httpx2 transition);
revisit at next dependency bump (ADR-003).

## Completed work (cumulative)

- Phase 0 items 0.1–0.15 above. Phase 0 Definition of Done satisfied (all 18 conditions
  of the directive verified; CI remote run is pending the owner's GitHub push and is
  recorded as an outstanding manual step, not a hidden gap).

## In progress

- None. Phase 0 closed; awaiting owner approval for Phase 1.

## Pending (future phases — NOT started, require owner approval)

- Phase 1: Supabase project provisioning (owner), connectivity + pgvector gate (ADR-006),
  auth integration, core schema + RLS migrations, ingestion pipeline (FR-001…019).
- Phase 2: hybrid retrieval + evidence references (FR-020…028); evaluation corpus assembly.
- Phase 3: agents, orchestrator, OpenRouter adapter, contracts, traces (FR-030…067); baseline.
- Phase 4: revisions, corrections, conflicts, full UI (FR-050…076).
- Phase 5: evaluation + deployment (SC-1…6, NFR measurement).
- Phases 6–8: consolidation, write-up, independent reproduction.

## Blockers

- None for Phase 0 completion.
- **Owner actions required before Phase 1:** create Supabase project (URL + keys), create
  OpenRouter API key, create GitHub remote and push (CI cannot run remotely until then).
  Docker Desktop needed only for `supabase start` (local stack).

## Technical decisions awaiting approval / verification

| Item | Kind | When |
|---|---|---|
| TD-11 model candidates | deferred decision | shortlist Phase 1–2; any paid connectivity test needs explicit approval |
| TD-03 embedding model | feasibility | Phase 1 |
| pgvector availability gate | verification | Phase 1 (ADR-006) |
| Supabase free-tier limits vs corpus size | verification | Phase 1 |
| Blueprint divergence (Supabase) noted in report | academic | Chapter 3/4 write-up |

## Tests and verification status

- Backend: 25 passing (unit: config validation/secret masking; api: health/CORS/no-product-routes).
- Frontend: 13 passing (config validation/placeholder handling; status page render/failure).
- Integration/contract/e2e: none yet — arrive with their phases (no fake tests written).
- CI: workflow committed; first remote run happens after the owner pushes to GitHub.

## Next recommended task

**Phase 1 — Application and ingestion foundation**, starting with: owner provisions Supabase
project → connectivity verification → pgvector gate → auth boundary → first reviewed
migrations (core provenance schema + RLS). Do not start without explicit owner approval.

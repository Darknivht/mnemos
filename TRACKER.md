# TRACKER.md — MNEMOS Project Tracker

Persistent status record. Items are marked complete **only** when acceptance criteria are
verified. Updated at every task boundary.

- **Current phase:** Final documentation milestone — ✅ report built (DOCX + PDF, 74 pp; main text 45 pp); software complete and live-verified
- **Current task:** Student completion of personal/admin placeholders; supervisor confirmation of ADR-015 divergence; Google key rotation (K13)
- **Last updated:** 2026-11-23

## Final report milestone — ✅ COMPLETE (2026-11-23)
- Authoritative evaluation run 3 executed after FR-062 trace fix (`2b188d0`):
  all run-2 behavioural outcomes replicated; usage now counts the verification
  call (13 calls, 6711+1411 tokens vs baseline 8 calls, 2033+154).
- 12 real screenshots captured and verified (no secrets/emails); 3 diagrams
  rendered from Mermaid source; evidence inventory + MAAUN compliance report
  written in `FINAL_SUBMISSION/`.
- Chapters 1–3 refined to implemented tense; Chapters 4–5 written from verified
  artifacts only; references audited (55 entries, all cited, APA 6th).
- Report: `FINAL_SUBMISSION/MNEMOS_Final_Year_Project_Report.docx/.pdf` —
  real heading styles, TOC/figure/table lists updated via Word COM, Roman/Arabic
  pagination, A4/TNR 12/1.5/justified per guide.
- Backend suite re-run at final tree: 223 offline passed; frontend 53 passed.

## Live verification — ✅ COMPLETE (2026-11-22, hosted Supabase project)

Credentials provided; project linked; migrations applied (5 total incl. 2 fixes).
- **24/24 integration tests pass** against the live DB: RLS isolation (A/B/anon),
  storage privacy + signed URLs, ingestion→retrieval→correction→revision
  lifecycle, conversation ownership, model E2E.
- **Two real schema defects found & fixed** (reviewed migrations): workspace
  SELECT policy RETURNING visibility; audit-field FKs → ON DELETE SET NULL.
- **First real MNEMOS-vs-RAG evaluation executed** (8 cases): honestly mixed,
  confounded by the free preview model — see EVALUATION_RESULTS.md.
- **Full browser walkthrough passed**: register → workspace → note ingestion →
  orchestrated ask → supported claim + verbatim evidence → execution trace →
  correction → superseded/current memory → revision-aware retrieval. Mobile
  390/360/768 verified. Two UX timeout/refresh defects found & fixed.

Remaining: a fair model comparison needs a structured-output-capable model
(the configured free preview model rate-limits and emits invalid schemas);
production hosting deployment (config ready, not yet hosted).

## Software completion (Stages 0–6) — see PHASE_STATUS.md

| Stage | Status |
|---|---|
| 0 reconciliation | VERIFIED (COMPLETION_AUDIT.md) |
| 1 backend gaps (traces/memory/usage/ready/rate-limit) | TESTED (206 backend) |
| 2 evaluation (offline) | TESTED offline / BLOCKED live |
| 3 frontend integration | TESTED (53 frontend) |
| 4 product UX | TESTED |
| 5 security/deploy/ops config | IMPLEMENTED / BLOCKED live deploy |
| 7-style audit/release/handover | VERIFIED offline (reports + docs) |

Blockers (exact actions in FINAL_SOFTWARE_COMPLETION_REPORT.md §9): Supabase
credentials, OpenRouter key+model, hosting. Integration tests + evaluation
runner are ready and skip/refuse honestly without them.

## Redesign checklist — ✅ COMPLETE

| Stage | Status | Verification |
|---|---|---|
| A audit + direction | ✅ | stack/pages/tokens audited; ADR-014 |
| B design system + landing | ✅ | tokens, primitives, landing at /, hero 3D, demo, features, agents, evidence, memory, CTA/footer |
| C authenticated app | ✅ | shell/sidebar, dashboard (real data), sign-in split; workspace/conversations/agents/sources/settings restyled via tokens |
| D motion + 3D | ✅ | Reveal/Spotlight/Tilt; lazy Babylon hero w/ fallback; reduced-motion respected |
| E responsive + quality | ✅ | 1440/1024/768/390/360 no overflow; keyboard/landmarks/tabindex fixed; build passes |

Verification: frontend 51 tests, backend 194 tests, lint/types/build clean;
live browser: WebGL hero renders, nav/dashboard/agents work, zero console
errors; Lighthouse best-practices 100. Backend contracts/auth/APIs unchanged.
Live Supabase/model evaluation still pending credentials (unchanged from 4C).

## Phase 3 checklist — ✅ CODE COMPLETE / ⚠️ LIVE VERIFICATION PENDING

| Subphase | Status | Verification |
|---|---|---|
| 3A hybrid retrieval | ✅ RRF + pgvector + FTS, evidence contract | 12 unit tests; SQL functions in integration suite (skip) |
| 3B grounded generation + baseline | ✅ adapter, claims, abstention, fair baseline, conversations | 15 adapter + generation tests; live model calls pending creds |
| 3C claim verification + inspection | ✅ separate call, DB-resolved evidence, failure≠support, UI | verification tests + AnswerPanel tests; live pending creds |

## Phase 4 checklist — ✅ CODE COMPLETE / ⚠️ LIVE EVALUATION PENDING

| Subphase | Status | Verification |
|---|---|---|
| 4A revision-aware memory | ✅ corrections, transitions, history, conflicts | 15 memory tests; E2E revision test written (skip) |
| 4B agents + orchestration + direct mode | ✅ deterministic orchestrator, 4 components, APIs, UI | 12 orchestrator tests; agent/conversation UI tests |
| 4C integration + evaluation + hardening | ✅ framework, dataset, scoring, runner, security tests, docs | 194 backend + 46 frontend tests pass; **live evaluation NOT run (no creds)** |

**Honest status:** all nine subphases are implemented and offline-verified.
Live Supabase deployment and the model-based evaluation require credentials
and Docker that are absent on this machine; integration tests skip with stated
reasons and the evaluation runner refuses to fabricate results. Run instructions:
docs/SUPABASE.md §8a, docs/EVALUATION_PROTOCOL.md.

## Phase 2 checklist — ✅ CODE COMPLETE / ⚠️ DB EXECUTION PENDING INFRASTRUCTURE

| Subphase | Status | Verification |
|---|---|---|
| 2A schema + provenance | ✅ migration written/reviewed; docs complete | ⚠️ not applied (no creds/Docker); constraint logic unit-tested |
| 2B ingestion pipeline | ✅ upload/notes/extraction/status/lifecycle + API + UI | 16 service tests + 10 extraction tests pass (real PDF/DOCX fixtures); 8 integration tests written, skip |
| 2C chunking + embeddings | ✅ deterministic chunker, local 384-d embedder verified (ONNX runtime, ADR-016) | 12 chunking tests + 4 real-model slow tests pass; vector storage pending stack |

Phase 2 integration audit: offline suite 100 passed + 4 slow passed; ruff/mypy clean;
frontend 39 passed, build clean. **Remote/local DB execution remains unverified**
(same blocker as 1B: no Supabase credentials, no Docker). Run instructions:
docs/SUPABASE.md §8a.

## Phase 1A checklist — ✅ COMPLETE (verified 2026-11-19)

| # | Task | Acceptance criteria | Status |
|---|---|---|---|
| 1A.1 | Inspect existing stack | Phase 0 tooling preserved; no dependency replaced | ✅ |
| 1A.2 | Frontend foundation | Routing, AppShell layout, ErrorBoundary, theme tokens, light/dark, UI primitives, loading/empty/error conventions | ✅ |
| 1A.3 | Backend foundation | Lifespan, structured logging, typed errors, contracts/, versioned routers, layering preserved | ✅ |
| 1A.4 | API contracts | Error envelope, X-Request-ID, /api/v1 (ADR-007), OpenAPI /docs dev-only, /health non-secret | ✅ |
| 1A.5 | FE/BE integration | Centralized ApiClient (timeout/typed errors/configurable base); live browser check: /health + /api/v1/meta via proxy, HTTP 200, zero console errors | ✅ |
| 1A.6 | Design system | Tokens (colour/type/spacing/radius/shadow/motion/breakpoints), themes, restrained identity (ADR-008) | ✅ |
| 1A.7 | Developer experience | Both servers start; build/lint/types/tests pass; README updated | ✅ |

Phase 1A verification: backend ruff/mypy/pytest **38 passed**; frontend eslint/prettier/
tsc/vitest **25 passed** + production build; live integration verified in browser
(network: GET /health 200, GET /api/v1/meta 200 through Vite proxy).
Note: an existing Vite dev server (same project) already occupied port 5173; verification
used it. Node≥25/jsdom localStorage shadowing fixed in vitest setup (documented).

## Phase 1C checklist — ✅ COMPLETE (verified 2026-11-19)

| # | Task | Acceptance criteria | Status |
|---|---|---|---|
| 1C.1 | Design direction | Restrained premium identity; no fake stats/feeds/dead buttons | ✅ |
| 1C.2 | Main layout | Sidebar (6 destinations), topbar, content region, UserMenu (identity/settings/sign-out) | ✅ |
| 1C.3 | Home | Welcome, product identity, real entry points, honest empty states, live status check | ✅ |
| 1C.4 | Conversation components | Header/message list/composer/metadata/agent indicator/evidence placeholder; both modes; execution honestly disabled | ✅ |
| 1C.5 | Agent directory | Exactly 4 blueprint components with responsibilities; all labelled planned | ✅ |
| 1C.6 | Knowledge workspace | Real workspace list/create when signed in; honest unconfigured/signed-out/empty states; knowledge areas labelled upcoming | ✅ |
| 1C.7 | Responsive | Verified at 1440/1024/768/390/360 across all 7 routes: no horizontal overflow; sidebar ≥1024, drawer below; drawer opens/closes (click + Escape) | ✅ |
| 1C.8 | Accessibility | Lighthouse accessibility **100**, best-practices **100**; contrast fixed (muted tokens now ≥4.5:1 both themes); semantic HTML, focus rings, 44px targets, reduced-motion | ✅ |
| 1C.9 | Real integration | Home status check live (200s); workspace CRUD wired to protected API; auth state reflected; no fabricated data | ✅ |

Phase 1C verification: frontend **39 tests passing** (11 files), lint/prettier/tsc/build clean;
browser checks: navigation works, theme persists across routes, drawer accessible,
zero console errors. SEO robots.txt note is irrelevant for a private app (not fixed).

## Phase 1B checklist — ✅ CODE COMPLETE / ⚠️ DB VERIFICATION PENDING INFRASTRUCTURE

| # | Task | Status |
|---|---|---|
| 1B.1 | Supabase configuration inspection | ✅ CLI present; no remote project; no .env; Docker absent — documented |
| 1B.2 | Foundational schema migrations | ✅ written + reviewed (non-destructive); ⚠️ not executed (no stack available) |
| 1B.3 | Auth integration (backend verify + frontend session) | ✅ JWT verification (HS256/JWKS), protected routes, AuthProvider, sign-in, UserMenu |
| 1B.4 | RLS policies + isolation tests | ✅ policies in migrations; 11 integration tests written; ⚠️ execution pending stack |
| 1B.5 | Storage foundation | ✅ private bucket migration + policies + docs; ⚠️ execution pending stack |
| 1B.6 | Migration/seed documentation | ✅ README conventions, rollback notes, seed policy, run instructions |
| 1B.7 | Repository layer boundaries | ✅ interfaces → Supabase impls → services → routes; agents never touch DB |

**Verification split (per directive):**
- Local/offline: backend 58 tests passing (incl. 20 new auth/ownership tests); frontend
  27 passing; ruff/mypy/eslint/tsc/build clean.
- Remote connectivity: **NOT tested — no credentials provided.**
- Local Supabase stack: **NOT started — Docker not installed.**
- Integration suite: 11 tests SKIP with stated reasons; run instructions in docs/SUPABASE.md §8a.

**Owner actions to complete 1B verification:** create Supabase project (or install Docker
Desktop), fill `.env` + `frontend/.env.local`, apply migrations (`supabase db push` after
review, or `supabase db reset` locally), run `uv run pytest -m integration`.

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

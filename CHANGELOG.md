# Changelog

All notable changes to MNEMOS are recorded here.

Convention: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) style, grouped as
`Added / Changed / Fixed / Removed / Security / Documentation`, newest first. Entries are
written per verified increment (not per commit), reference requirement IDs where applicable,
and never claim unverified functionality. Version numbers stay `0.0.x` until the first
product increment; the project does not use semantic-release automation.

## [Unreleased]

### Changed — ONNX embedding runtime (2026-12-06)

- `LocalEmbedder` now runs all-MiniLM-L6-v2 on ONNX Runtime via `fastembed`
  0.9 instead of torch/sentence-transformers (ADR-016). Measured on this
  machine: peak RSS 253 MB vs 571 MB, identical vectors (cosine 1.0, max
  element difference 0.0) — stored vectors stay compatible, no reindex.
- `backend/uv.lock` drops torch and the CUDA/NVIDIA wheels; deployment
  Dockerfiles pre-download the ONNX weights into `FASTEMBED_CACHE_PATH`.
- Not yet verified on a 512 MB host: ONNX makes that tier plausible, not
  guaranteed.

### Added — Free hosting tooling (2026-12-06)

- `render.yaml` Blueprint: free Docker backend + static frontend on Render.
- `deploy/render/Dockerfile`: Render-compatible image listening on `$PORT`.
- `.github/workflows/keepalive.yml`: scheduled `/health` ping (public repos).
- `docs/DEPLOYMENT_GUIDE.md`: free-tier setup, cron keep-alive, and the
  512 MB memory limitation. No deployment was performed; unverified until run.

### Added — Final report milestone (2026-11-23)

- Authoritative evaluation run 3 (`evaluation_report_final.json`, git 2b188d0):
  corrected usage accounting after the FR-062 fix; every run-2 behavioural
  outcome replicated; honest negatives retained (false abstention, incomplete
  multi-passage answer, higher median and p95 latency).
- Complete MAAUN-compliant final report: `FINAL_SUBMISSION/
  MNEMOS_Final_Year_Project_Report.docx/.pdf` (74 pages; main text 45), real
  heading styles, updated TOC/figure/table lists, Roman/Arabic pagination,
  12 verified real screenshots, 3 rendered diagrams, 55 audited APA-6th
  references, appendices A–E.
- `FINAL_REPORT_EVIDENCE_INVENTORY.md`, `FINAL_MAAUN_COMPLIANCE_REPORT.md`,
  `FINAL_REPORT_CHANGELOG.md` in FINAL_SUBMISSION/.

### Fixed

- Verification model call missing from trace usage accounting (FR-062): the
  verification service now exposes model id/usage/duration and the orchestrator
  records them on the claim_support step; 2 new tests naming FR-062 (2b188d0).
- Workspace page copy still described ingestion as a future phase (6edd664).
- Chapter Three table numbering gap (3.4/3.5 → 3.3/3.4) and figure order
  (sequence diagram now Figure 3.2, ER diagram Figure 3.3, matching first
  appearance); Table 2.1 caption moved above its table.
- cp1252→UTF-8 mojibake introduced into Chapter Three by a PowerShell
  round-trip; repaired and verified clean across all chapter files.

### Documentation

- Chapters 1–3 refined from planned to implemented tense; Chapters 4–5 written
  from verified artifacts only; KNOWN_ISSUES updated (K1–K3 resolved; K13 key
  rotation, K14 free-tier caveat, K15 verifier limits added); TRACKER updated.

### Added — Software completion Stages 0–6 (2026-11-20)

- Stage 0: COMPLETION_AUDIT reconciled the ACTUAL tree (194 backend / 51 frontend
  tests, 3 migrations, 18 paths) against the prompt's stale reported baseline;
  genuine gaps G1–G18 identified.
- Stage 1: execution-trace, memory-listing and usage read APIs; /ready endpoint;
  sliding-window rate limiting on /ask + /upload (typed 429 + Retry-After).
- Stage 2: offline retrieval evaluation with REAL local embeddings + production
  RRF — actual results (recall@5 1.0, MRR 1.0, nDCG 0.987); live eval blocked.
- Stage 3/4: Memory workspace page, retrieval inspector, ExecutionTrace panel,
  onboarding, accessible toasts, password recovery, graceful 401 handling,
  privacy disclosure; removed stale disabled-composer messaging.
- Stage 5: backend/frontend Dockerfiles, nginx SPA proxy, docker-compose, CI
  secret-scan + migration gates; THREAT_MODEL + 6 operational runbooks.
- Stage 6: API_DOCUMENTATION (generated), REQUIREMENTS_TRACEABILITY, TESTING,
  KNOWN_ISSUES, PHASE_STATUS, FINAL_SOFTWARE_COMPLETION_REPORT.
- Tests: backend 206 passed (+12), frontend 53 passed (+2); ruff/mypy/eslint/tsc
  clean; builds pass. Live Supabase/OpenRouter/deployment remain BLOCKED on
  credentials (documented, prepared, never fabricated).

### Added — Premium product redesign (2026-11-20, ADR-014)

- Public landing page at `/`: hero with lazy-loaded Babylon.js knowledge
  network (cursor parallax, glow, reduced-motion SVG fallback), interactive
  labelled pipeline demonstration, varied feature sections, agent showcase,
  evidence + memory sections, CTA and footer.
- Authenticated app relocated to `/app/*`; all backend contracts preserved.
- Dark-first design identity: new token system, original brand mark,
  complementary light theme; refined collapsible sidebar shell with icons,
  blurred topbar, mobile drawer.
- Dashboard loads real sources/conversations/conflicts with premium empty
  states; split-panel sign-in experience.
- Motion system (motion library): scroll reveals, cursor spotlight, tilt,
  micro-interactions — all reduced-motion aware, pointer-safe.
- Dependencies added: motion, lucide-react, @babylonjs/core (deep imports,
  tree-shaken; hero scene lazy-loaded only).
- Tests: frontend 51 passing (+5 landing); backend 194 unchanged. Responsive
  verified 1440/1024/768/390/360; Lighthouse best-practices 100; live WebGL
  hero confirmed in browser.

### Added — Phases 3 & 4: retrieval, generation, verification, memory, orchestration, evaluation (2026-11-20)

- **3A** Hybrid retrieval: RRF fusion over pgvector cosine + PostgreSQL FTS
  (SECURITY INVOKER, RLS-scoped), relevance floor, bounded limits, stable
  evidence refs, diagnostic-only scores (ADR-013). 12 unit tests.
- **3B** OpenRouter adapter (config models, typed errors, bounded retries,
  usage logging); grounded claim generation with evidence-id enforcement and
  abstention; conventional RAG baseline as a distinct fair path; conversation
  persistence. 15 adapter fault-injection tests + generation tests.
- **3C** Claim-level verification: separate model call, DB-resolved evidence,
  foreign/invalid refs rejected pre-call, failure≠support, conflicts reported
  with both sides; rule-based answer status; evidence inspection UI.
- **4A** Revision-aware memory: corrections create new versions/chunks with
  explicit links (old preserved), restricted status transitions, history,
  user-only conflict resolution. 15 memory tests.
- **4B** Deterministic orchestrator (validate→retrieve→generate→verify→status
  →trace), direct-specialist conversation mode, chat/conversations/memory APIs,
  agent directory + conversation UI wired to real APIs. 12 orchestrator tests.
- **4C** Evaluation framework: synthetic dataset (5 scenarios), deterministic
  scoring (whole-answer vs attribution separated), IR metrics, reproducible
  runner requiring live credentials (no fabricated results); prompt-injection
  structural tests; E2E integration suite. Docs: AGENT_ARCHITECTURE,
  RETRIEVAL_DESIGN, INGESTION_PIPELINE, EVIDENCE_VERIFICATION,
  MEMORY_REVISION_MODEL, EVALUATION_PROTOCOL/DATASET, SECURITY_REVIEW,
  DEPLOYMENT_GUIDE, USER_GUIDE.
- Tests: backend 194 passing (+94) + 4 slow real-model; 24 integration tests
  written (skip without stack). Frontend 46 passing (+7). ruff/mypy/eslint/tsc
  clean; builds pass.
- **NOT executed:** live Supabase deployment, live model evaluation (no
  credentials/Docker on this machine) — reported honestly, run instructions
  in docs/SUPABASE.md §8a and docs/EVALUATION_PROTOCOL.md.

### Added — Phase 2: knowledge infrastructure and ingestion (2026-11-20)

- **2A** Knowledge schema migration: source/document_version/chunk/embedding,
  revision_link, conflict, conversation/message, interaction/step; enums,
  requirement-carrying constraints, membership RLS (owner-only writes, no
  version/chunk deletes), GIN tsvector + HNSW cosine indexes, SECURITY INVOKER
  retrieval functions (`match_chunks`, `lexical_chunks`). Docs:
  DATABASE_SCHEMA.md, PROVENANCE_MODEL.md, DATA_DICTIONARY.md (ADR-010).
- **2B** Ingestion pipeline: sniffed MIME validation, filename sanitization,
  20 MiB limit, sha256 idempotency, private storage of originals, extraction
  (text/markdown/PDF-with-pages/DOCX), notes as sources, explicit processing
  statuses, owner-gated deletion with cascade + storage cleanup. API:
  upload/notes/list/detail/delete. Frontend: KnowledgePanel (real upload,
  note form, status badges, details, delete).
- **2C** Deterministic paragraph-window chunking with exact offsets (ADR-012);
  local embedding adapter (all-MiniLM-L6-v2, 384-d verified on this machine,
  ADR-011) with dimension validation and test-only HashEmbedder; embedding
  upsert (retry-safe); model identity recorded per vector.
- Tests: backend 100 passing (+42: extraction incl. real generated PDF/DOCX
  fixtures, chunking invariants, ingestion lifecycle fakes) + 4 slow real-model
  tests passing + 8 new knowledge integration tests (skip without stack;
  19 integration total). Frontend 39 passing.
- Dependencies: pypdf 6, python-docx 1.2, sentence-transformers 5 (torch CPU),
  python-multipart — justified in ADR-011/012 and ingestion docs.

### Added — Phase 1C: responsive application shell (2026-11-19)

- Full shell: sidebar navigation (Home, Knowledge Workspace, Conversations, Agents,
  Sources & Evidence, Settings), mobile drawer, UserMenu with real session state.
- Home: product identity, real entry points, honest empty states, live system status.
- Conversations: shared components (header, message list, composer, evidence placeholders)
  supporting orchestrated and direct-specialist modes; execution honestly disabled.
- Agents: directory of the four blueprint components with responsibilities, all labelled
  planned/not operational.
- Workspace: real list/create against the protected API when signed in; honest states
  otherwise; knowledge areas clearly labelled upcoming.
- Settings: working theme preference (light/dark/system) and account actions.
- Accessibility: Lighthouse accessibility 100 / best-practices 100; muted-text contrast
  fixed to ≥4.5:1 in both themes.
- Responsive verified at 1440/1024/768/390/360 px on all routes (no overflow).
- Frontend tests: 39 passing (was 27).

### Added — Phase 1B: Supabase integration and database architecture (2026-11-19)

- Migrations (non-destructive, reviewed, NOT applied remotely): foundational schema
  (profile/workspace/workspace_member/user_preference, triggers, deny-by-default RLS,
  explicit grants) and private `documents` storage bucket (owner-scoped paths, 20 MiB,
  PDF/DOCX/TXT/MD).
- Backend: Supabase JWT verification (HS256 + JWKS, ADR-009); user-scoped and privileged
  client factories; repository interfaces + Supabase implementations; WorkspaceService
  with ownership enforcement; protected `/api/v1/me` and `/api/v1/workspaces` CRUD.
- Frontend: AuthProvider (real supabase-js sessions), sign-in/sign-up page, UserMenu
  (identity/settings/sign-out), typed WorkspaceApi; honest unconfigured states.
- Tests: backend 58 passing (+20: token verification, auth boundary, ownership rules);
  11 RLS/storage integration tests written — skipped with stated reasons (no Docker,
  no remote credentials); frontend 27 passing (+2).
- Dependencies: supabase-py 2.34, PyJWT[crypto] 2.15 (justified in ADR-009); lockfile updated.

### Added — Phase 1A: application infrastructure (2026-11-19)

- Backend: versioned API surface `/api/v1` (ADR-007) with `/meta`; common error envelope
  for all failures (domain errors, schema validation, HTTP, unexpected) with sanitized
  messages; `X-Request-ID` correlation middleware; structured logging (JSON in production)
  with request-id context; application lifespan logging; OpenAPI docs (dev only).
- Backend: local Supabase URL support (`http://127.0.0.1|localhost`) for the CLI stack.
- Frontend: routing (react-router 7), AppShell layout (persistent sidebar ≥1024px, mobile
  drawer with Escape/overlay close, sticky topbar), PageHeader; ErrorBoundary;
  ThemeProvider (light/dark/system, persisted); design tokens + global styles (ADR-008);
  UI primitives (Button, Badge, Spinner, EmptyState, ErrorState); AsyncState convention.
- Frontend: centralized typed ApiClient (envelope normalization, timeout, abort, bearer
  support, configurable base); contracts mirror of backend Pydantic models; Home page
  performs a real backend integration check (`/health` + `/api/v1/meta`).
- Tests: backend 38 passing (was 25); frontend 25 passing (was 13). Live browser
  verification of frontend↔backend communication through the dev proxy.

### Fixed

- Frontend test environment: Node ≥25 experimental `localStorage` global shadowed jsdom's
  Storage in Vitest; setup now re-exposes jsdom storage deterministically.

### Added — Phase 0: engineering foundation (2026-11-19)

- Git repository initialized on `main`; existing academic artifacts preserved untouched
  (ADR-005).
- Backend foundation: Python 3.12 + FastAPI app factory, validated environment configuration
  (`SecretStr` masking, placeholder detection, fail-fast validation), `/health` endpoint
  reporting integration configuration status without secrets (FR-064/065 foundation,
  NFR-004/006).
- Frontend foundation: React 19 + TypeScript 5.9 + Vite 7; typed config validation, backend
  API client, Supabase browser-client factory (anon key only), Phase 0 status page.
- Supabase CLI project (`supabase/config.toml`, migrations directory + conventions, empty
  seed policy). No schema created (ADR-001).
- OpenRouter configuration schema and integration strategy; no adapter code, no paid calls
  (ADR-004).
- Environment templates: `.env.example`, `frontend/.env.example`; secret git-exclusions.
- Quality tooling: ruff (incl. security rules) + mypy strict; ESLint 10 + Prettier + tsc
  strict; lockfiles (`uv.lock`, `package-lock.json`).
- Testing foundation: 25 backend tests (pytest) + 13 frontend tests (Vitest/Testing Library),
  all passing.
- CI: GitHub Actions workflow (lint → typecheck → tests → build, both stacks).
- Developer scripts: `setup.ps1`, `check.ps1`, `dev-backend.ps1`, `dev-frontend.ps1`.

### Documentation

- Control documents: README, AGENTS, RULES, ARCHITECTURE, REQUIREMENTS (full FR/NFR/SC
  register with traceability), DECISIONS + ADR-001…006, TRACKER, CONTRIBUTING, CHANGELOG.
- Strategy documents: docs/SUPABASE.md, docs/OPENROUTER.md, docs/SECURITY.md,
  docs/ENVIRONMENT.md.

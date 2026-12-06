# DECISIONS.md — Architecture Decision Record Index

Every significant engineering decision is recorded here and detailed in `docs/adr/`.
Statuses: `Accepted` (in force), `Proposed` (awaiting confirmation), `Superseded`.
Decisions that diverge from the blueprint are flagged explicitly (blueprint §14.2 requires
divergences to be recorded, not tolerated silently).

| ID | Date | Decision | Status | Diverges from blueprint? |
|---|---|---|---|---|
| [ADR-001](docs/adr/ADR-001-supabase-managed-database.md) | 2026-11-19 | Supabase managed PostgreSQL as the database platform (Auth, Storage, RLS) | Accepted | Yes — replaces self-managed PostgreSQL proposal (TD-02/TD-15); information content unchanged |
| [ADR-002](docs/adr/ADR-002-frontend-react-vite-typescript.md) | 2026-11-19 | React 19 + TypeScript 5.9 + Vite 7 SPA; Vitest 4 testing | Accepted | No — confirms TD-06 candidate |
| [ADR-003](docs/adr/ADR-003-backend-python-fastapi.md) | 2026-11-19 | Python 3.12 (pinned via uv) + FastAPI + Pydantic v2 | Accepted | No — confirms TD-01 candidate; pins version |
| [ADR-004](docs/adr/ADR-004-openrouter-adapter.md) | 2026-11-19 | Single OpenRouter adapter; config-driven model ids; no model preselected | Accepted | No — implements TD-05 (SPECIFIED) |
| [ADR-005](docs/adr/ADR-005-repository-architecture.md) | 2026-11-19 | Monorepo: backend/ + frontend/ + supabase/ + docs/; layered backend; academic files preserved | Accepted | Refines TD-15 deployment view |
| [ADR-006](docs/adr/ADR-006-vector-storage-pgvector.md) | 2026-11-19 | pgvector on Supabase for embeddings; local embedding model; availability gate before Phase 2 | Accepted (with verification gate) | No — confirms TD-02/TD-03 direction on managed platform |
| [ADR-007](docs/adr/ADR-007-api-versioning-contracts.md) | 2026-11-19 | Path versioning `/api/v1`; common error envelope; X-Request-ID correlation; Pydantic↔TS contract mirrors | Accepted | No — resolves the Phase 0 deferred versioning decision |
| [ADR-008](docs/adr/ADR-008-design-system-foundation.md) | 2026-11-19 | CSS Modules + design tokens; light/dark/system themes; documented breakpoint contract | Accepted | No — new foundation decision |
| [ADR-009](docs/adr/ADR-009-supabase-access-auth.md) | 2026-11-19 | supabase-py PostgREST access with user JWT (RLS everywhere); PyJWT HS256/JWKS verification; repository interfaces; foundational schema only | Accepted | Refines ADR-001 implementation detail |
| [ADR-010](docs/adr/ADR-010-knowledge-schema.md) | 2026-11-20 | Full knowledge/trace/conversation schema in one reviewed migration; pgvector 384-d; invoker retrieval functions | Accepted (deployment pending) | Implements blueprint §5 on Supabase |
| [ADR-011](docs/adr/ADR-011-local-embeddings.md) | 2026-11-20 | Local all-MiniLM-L6-v2 embeddings (384-d, verified); OpenRouter not used for embeddings | Accepted (runtime superseded by ADR-016) | Confirms TD-03; documents gateway incompatibility |
| [ADR-012](docs/adr/ADR-012-chunking-strategy.md) | 2026-11-20 | Paragraph-window-v1 chunking: 1200 chars / 200 overlap, exact offsets, deterministic | Accepted (values tunable in 4C) | Implements TD-12 initial values |
| [ADR-013](docs/adr/ADR-013-hybrid-retrieval-rrf.md) | 2026-11-20 | Hybrid retrieval via RRF(k=60) over pgvector cosine + PostgreSQL FTS; floor 0.30 | Accepted | Implements FR-020/021, TD-04 |
| [ADR-014](docs/adr/ADR-014-premium-redesign.md) | 2026-11-20 | Premium redesign: dark-first identity, landing at /, app at /app, motion + lucide + lazy Babylon hero | Accepted | Frontend-only; backend contracts preserved |
| [ADR-015](docs/adr/ADR-015-configurable-model-provider.md) | 2026-11-22 | Configurable provider: OpenRouter (approved primary) + Google AI Studio via LLM_PROVIDER; shared OpenAI-compatible adapter | Accepted | Scope note: evaluation may run via Google; supervisor review flagged |
| [ADR-016](docs/adr/ADR-016-onnx-embeddings-runtime.md) | 2026-12-06 | ONNX Runtime (fastembed) for local all-MiniLM-L6-v2 embeddings; identical 384-d vectors, 253 MB vs 571 MB peak RSS | Accepted | No — runtime refinement of ADR-011; enables 512 MB free hosting |

## Decisions deferred (tracked, not yet made)

| Topic | Blueprint ref | Resolve by | Notes |
|---|---|---|---|
| Language model selection | TD-11 | Phase 3 (shortlist earlier) | Requires feasibility checks + user approval for any paid connectivity test |
| Chunk size / overlap | TD-12 | measured, Phase 5 | Initial values proposed in Phase 1 |
| Relevance floor | TD-13 | measured, Phase 5 | |
| Passage limit | TD-14 | measured, Phase 5 | |
| Embedding model choice | TD-03 | Phase 1 feasibility | CPU-only constraint (NFR-002); sentence-transformer family proposed |
| API versioning scheme | — | ~~first product endpoint (Phase 1)~~ **resolved: ADR-007** | `/api/v1` path versioning |
| E2E test tool | TD-10 | Phase 4 | Playwright-class tool; record as ADR then |
| Hosting/deployment target | TD-15 | Phase 5 | Local-first per NFR-008; Supabase is remote-managed regardless |

## Decision procedure

1. Identify the decision and the requirement/constraint it serves.
2. Evaluate alternatives against: correctness, maintainability, reproducibility, cost,
   CPU-only hardware, team size (one developer + AI agents), replaceability.
3. Write the ADR (context, decision, alternatives, consequences, status).
4. If it diverges from an authoritative document, flag the divergence and surface it to the
   user; academic scope changes additionally require supervisor approval.
5. Update this index and TRACKER.md.

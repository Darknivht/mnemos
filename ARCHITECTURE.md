# ARCHITECTURE.md — MNEMOS Initial Architecture

Status labels follow the blueprint: **CONFIRMED** (fixed by proposal/blueprint or a recorded
decision), **PROPOSED** (recommended, pending implementation confirmation), **DEFERRED**
(must be resolved before the dependent phase closes).

## 1. System context

MNEMOS is a single-user (or few-user) personal knowledge workspace. The user submits documents
and notes, asks questions, inspects evidence, records corrections, and reviews revisions and
conflicts. All answers are grounded in the user's own corpus; the system never answers from
model parametric knowledge and never browses the web.

**CONFIRMED** (proposal §1.7, blueprint §1):

- Exactly four agent components: orchestrator + retrieval + memory management + verification.
- OpenRouter is the model-access/routing layer, not a model; no model preselected (TD-11).
- One database; provenance and vectors live together.
- Deterministic orchestrator control flow; verification is a separate model call.

**CONFIRMED by decision** (ADR-001): the database platform is **Supabase managed PostgreSQL**
(with Supabase Auth, Storage, RLS), superseding the blueprint's self-managed PostgreSQL
proposal. The blueprint's information-content requirements are unchanged.

```mermaid
flowchart TB
    U["User (browser)"]
    subgraph CLIENT["Frontend — React 19 + TypeScript (Vite)"]
        UI["Status page (Phase 0)<br/>future: submit, browse, ask, inspect, correct"]
        SBC["supabase-js browser client<br/>(anon key + RLS only)"]
    end
    subgraph SERVER["Backend — Python 3.12 + FastAPI (single process)"]
        API["API routes<br/>(/health only in Phase 0)"]
        SVC["Application services<br/>ownership checks, transactions"]
        ORC["Orchestrator (Phase 3)<br/>fixed sequence: validate → retrieve → generate → verify"]
        RET["Retrieval specialist (Phase 2/3)"]
        MEM["Memory management specialist (Phase 3/4)"]
        VER["Verification specialist (Phase 3)"]
        ADP["OpenRouter adapter (Phase 3)<br/>config model ids, timeouts, bounded retries,<br/>typed errors, usage logging"]
        REPO["Repositories (db/)<br/>the only SQL path"]
    end
    subgraph SUPABASE["Supabase (managed)"]
        AUTH["Auth (identity, JWT)"]
        PG["PostgreSQL + pgvector<br/>sources, versions, chunks, embeddings,<br/>provenance, revision links, traces"]
        STG["Storage (private buckets)<br/>original documents"]
    end
    ORT["OpenRouter API"]
    LLM["Selected model (by configuration)"]

    U --> UI
    UI -->|"HTTPS JSON (JWT)"| API
    UI --> SBC
    SBC -->|"anon key, RLS-enforced"| AUTH
    SBC -.->|"RLS-enforced reads (planned)"| PG
    API --> SVC
    SVC --> ORC
    ORC --> RET
    ORC --> MEM
    ORC --> VER
    RET --> ADP
    VER --> ADP
    ORC --> SVC
    SVC --> REPO
    REPO -->|"parameterized SQL / supabase-py"| PG
    SVC --> STG
    ADP -->|"HTTPS, server-side key"| ORT
    ORT --> LLM
```

## 2. Major components and responsibilities

| Component | Responsibility | Status |
|---|---|---|
| Frontend (React SPA) | Submit/browse/ask/inspect/correct workflows; one-action evidence access; never holds secrets | Tooling CONFIRMED (ADR-002); screens future |
| API layer (FastAPI routes) | HTTP boundary, request validation, auth context extraction, error shaping | CONFIRMED (ADR-003); only `/health` exists |
| Application services | Business operations, ownership enforcement, transactions, orchestration entry points | CONFIRMED pattern; implementations future |
| Repositories (`db/`) | All database access; typed interfaces; parameterized queries only | CONFIRMED pattern; implementations future |
| Orchestrator | Fixed-sequence dispatch, schema validation of each step, response assembly, trace writing | CONFIRMED behaviour (blueprint §4.3); Phase 3 |
| Retrieval specialist | Hybrid semantic+lexical retrieval, evidence references, revision-status filtering, relevance floor | CONFIRMED behaviour; Phase 2/3 |
| Memory management specialist | Sources, versions, corrections, status transitions, history; transactional writes | CONFIRMED behaviour; Phase 3/4 |
| Verification specialist | Per-claim supported/unsupported/unclear judgements; candidate-conflict reporting | CONFIRMED behaviour; Phase 3 |
| OpenRouter adapter | Sole model path: normalization, validation, timeouts, retries, typed errors, usage logs | CONFIRMED behaviour (ADR-004); Phase 3 |
| Supabase PostgreSQL | Durable provenance + embeddings + traces; RLS; constraints backstopping requirements | CONFIRMED platform (ADR-001) |
| Supabase Auth | Identity provider; JWTs verified server-side | CONFIRMED plan; Phase 1 |
| Supabase Storage | Original uploaded files, private user-scoped buckets | PROPOSED (docs/SUPABASE.md §5); Phase 1 |

## 3. Communication boundaries

- **Browser → backend**: HTTPS JSON; Supabase JWT in `Authorization` header (Phase 1+).
  CORS allow-list = configured frontend origin only.
- **Browser → Supabase**: only via `supabase-js` with the public anon key; every access is
  RLS-enforced. The browser never receives the service-role key or OpenRouter key.
- **Backend → Supabase**: repositories use controlled clients/parameterized SQL. Privileged
  (service-role) operations are server-side only and exceptional, not the default path.
- **Between components**: in-process typed contracts (Pydantic), validated at both ends
  (FR-061). No network hops between agents — they are modules, not services (blueprint §4.1).
- **Backend → OpenRouter**: HTTPS via the adapter only. Nothing else in the codebase makes
  model calls.
- **Agents → data**: agents call services; services call repositories. Agents never receive
  a DB connection and never generate SQL.

## 4. Data-flow overview (future phases, CONFIRMED behaviour)

1. **Ingest (W1)**: validate file → extract text → chunk with overlap → build provenance per
   chunk (source, version, offsets, page, timestamp, status) → embed (local model, id+version
   recorded) → transactional store. Original file → private Storage bucket.
2. **Ask (W2)**: validate + resolve workspace → retrieve (hybrid, workspace-scoped, superseded
   excluded, bounded, relevance floor) → generate claims with evidence refs → verify each claim
   separately → set response status → write trace → return. Empty retrieval or generation
   decline ⇒ `insufficient_evidence`, stated explicitly.
3. **Inspect (W3)**: resolve evidence ref → open exact version at exact offsets → show status;
   superseded ⇒ show successor; conflict ⇒ show both passages.
4. **Correct (W4)**: new version + new chunk `current`; prior chunk `superseded` with successor
   link; prior rows never deleted; history queryable.

## 5. Database integration

- Platform: Supabase managed PostgreSQL 17 (local CLI matches remote major version).
- **Phase 1B (implemented, not yet applied to any database):** foundational migrations
  exist — `profile`, `workspace`, `workspace_member`, `user_preference` with triggers,
  deny-by-default RLS and explicit grants; private `documents` storage bucket with
  owner-scoped policies. Knowledge entities (blueprint §5) remain deferred.
- Access architecture (ADR-009): backend uses supabase-py PostgREST with the user's
  verified JWT, so RLS applies to backend queries too; repositories are the only data
  path; services enforce ownership on top; privileged service-role client is exceptional.
- Identity: Supabase access tokens verified server-side (PyJWT; HS256 secret or JWKS).
- pgvector: extension availability must be verified on the project before Phase 2 (ADR-006).
- Migrations: CLI-generated, version-controlled, append-only (`supabase/migrations/README.md`).
- Embeddings: local sentence-transformer-family model (PROPOSED, TD-03); model id/version/
  dimensions stored per vector; incomparable vectors never mixed in one search (FR-018).

## 6. AI integration

- OpenRouter adapter is the only model path; configuration-driven model ids per responsibility
  (`OPENROUTER_MODEL_DEFAULT/RETRIEVAL/MEMORY/VERIFICATION`), all empty until feasibility
  checks select candidates (TD-11 DEFERRED).
- Structured outputs schema-validated; malformed output is a typed error (FR-061, R-04).
- Timeouts + bounded retries with backoff; typed error classes; usage/cost logging per call.
- Capability differences between models (tool calling, JSON mode, context length) are checked
  during candidate selection, never assumed.
- Embeddings are NOT OpenRouter calls: they run locally (cost, privacy, reproducibility).

## 7. Security boundaries

| Boundary | Enforcement |
|---|---|
| Identity | Supabase Auth JWT, verified server-side (Phase 1) |
| Ownership | RLS policies + service-level workspace checks; forged ids return nothing (FR-003) |
| Secrets | Server env only; `SecretStr` masking; never in bundles/logs/payloads (FR-064, NFR-004) |
| Uploads | Type+size validation, private buckets, user-scoped paths, signed URLs (Phase 1) |
| Model I/O | Passages minimized; outputs untrusted; prompt-injection posture (docs/SECURITY.md §8) |
| Transport | HTTPS everywhere external; explicit CORS |

## 8. Architectural assumptions

1. Supabase free tier suffices for a prototype corpus (verify DB size + Storage limits in Phase 1).
2. pgvector is available on the Supabase project (verify before Phase 2; fallback recorded in ADR-006).
3. A local embedding model runs acceptably on CPU-only hardware (NFR-002; verify in Phase 1).
4. OpenRouter remains reachable and affordable for evaluation-scale usage (R-08).
5. Single-process deployment is sufficient (NFR-008); no horizontal scaling requirement exists.
6. Internet access is available at runtime for Auth/model calls; the corpus itself stays in Supabase.

## 9. Known risks (carried from blueprint §13 plus Phase 0 additions)

| Risk | Mitigation |
|---|---|
| R-01…R-10 (blueprint register) | Tracked in blueprint §13; unchanged |
| Supabase divergence from blueprint text | Recorded in ADR-001; report Chapter 3/4 must state the final platform |
| pgvector unavailable/quota-limited on chosen tier | Verify in Phase 1; ADR-006 fallback path |
| Managed-platform latency affects NFR-001 measurements | Record provider latency separately in traces |
| Free-tier pausing after inactivity | Documented in docs/SUPABASE.md; not a correctness issue |
| New Python 3.15 on dev machine vs ecosystem | Pinned 3.12 via uv (ADR-003); reproducible |

## 10. Implementation status

- **Phase 0 (complete):** configuration validation, `/health`, tooling, CI, migration
  scaffolding, documentation.
- **Phase 1A (complete):** versioned `/api/v1` surface with common error envelope and
  `X-Request-ID` correlation (ADR-007), structured logging, typed domain errors, app
  lifecycle, frontend routing + AppShell layout, design tokens and light/dark themes
  (ADR-008), centralized typed ApiClient, live frontend↔backend integration check.
- **Phase 1B (code complete; remote/local DB verification pending infrastructure):**
  foundational migrations + RLS + private storage bucket; server-side JWT verification;
  repository/service/route layer for identity + workspaces; frontend auth sessions,
  sign-in page, user menu; 11 RLS/storage integration tests written (skip without a
  Supabase stack — Docker/credentials unavailable on this machine).
- **Phase 1C (complete):** responsive application shell (sidebar/drawer, 6 routes), home
  with live status, conversation components for both modes (execution honestly disabled),
  agent directory (4 blueprint components, labelled planned), workspace UI wired to the
  protected API, working theme settings; Lighthouse accessibility 100; responsive verified
  at 1440/1024/768/390/360 px.
- **Not implemented:** everything labelled "future"/"Phase n" above — ingestion,
  retrieval, agents, chat execution, corrections.

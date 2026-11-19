# REQUIREMENTS.md — MNEMOS Requirement Register

Source of truth: the approved proposal (`proposal.txt`) and the Software Implementation
Blueprint (`MNEMOS/MNEMOS_Software_Implementation_Blueprint.md`, §2–3, §1.5). IDs are the
blueprint's stable IDs — **never renumber or reuse them**. This register adds traceability to
objectives and implementation phases; it does not invent new product requirements.

Objectives (proposal §1.4):

| Obj | Objective (abridged) |
|---|---|
| O1 | Literature review (academic; no software requirement) |
| O2 | Elicit/specify functional and non-functional requirements |
| O3 | Design provenance and revision model (source ids, locations, timestamps, status, revision links) |
| O4 | Implement ingestion, evidence-linked retrieval and responses with source references |
| O5 | Implement orchestrator + retrieval, memory management, verification specialists |
| O6 | Integrate OpenRouter with configurable compatible models |
| O7 | Evaluate against conventional RAG baseline (correctness, attribution, updates, conflicts, insufficient evidence) |

Status legend: `pending` (not implemented), `foundation` (Phase 0 groundwork only),
`implemented` (tests pass naming the ID). **Nothing is `implemented` in Phase 0** except
foundation-level configuration/secret behaviours noted below.

## Functional requirements

### Workspace and access (Phase 1)

| ID | Requirement (abridged — full text in blueprint §2.1) | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-001 | Create, list, select workspaces | M | O2,O4 | 1 | API implemented+tested (1B); UI list/create (1C); DB execution pending credentials |
| FR-002 | All records scoped to exactly one workspace | M | O3 | 1 | pending |
| FR-003 | Server-side rejection of cross-workspace access | M | O2 | 1 | JWT verification + service ownership tests pass (1B); RLS integration tests written, execution pending credentials |
| FR-004 | Workspace creation time and owner recorded | S | O3 | 1 | pending |

### Ingestion (Phase 1)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-010 | Accept PDF, DOCX, plain text | M | O4 | 1 | pending |
| FR-011 | Validate file type/size before processing; explanatory rejection | M | O4 | 1 | pending |
| FR-012 | Extract text; normalise whitespace/encoding | M | O4 | 1 | pending |
| FR-013 | Preserve paragraph boundaries where format allows | M | O3,O4 | 1 | pending |
| FR-014 | Reject documents with no recoverable text | M | O4 | 1 | pending |
| FR-015 | Size-bounded chunking with overlap at boundaries | M | O4 | 1 | pending |
| FR-016 | Per-chunk provenance: source id, ordinal, offsets, page label, timestamp, status | M | O3 | 1 | pending |
| FR-017 | Store embedding with model id and version | M | O3,O4 | 1 | pending |
| FR-018 | Mark stale-embedding chunks for reindex; never mix incomparable vectors | M | O4 | 1 | pending |
| FR-019 | Source-level record: filename, media type, submission time, version | M | O3 | 1 | pending |

### Retrieval (Phase 2)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-020 | Hybrid semantic + lexical retrieval | M | O4 | 2 | pending |
| FR-021 | Exact matching for identifiers, names, dates, numbers | M | O4 | 2 | pending |
| FR-022 | Retrieval restricted to requested workspace | M | O2,O4 | 2 | pending |
| FR-023 | Superseded chunks excluded from ordinary retrieval | M | O3,O4 | 2 | pending |
| FR-024 | Superseded chunks reachable via explicit inspection | M | O3 | 2 | pending |
| FR-025 | Bounded passage count (configured limit; reject, don't clamp) | M | O4 | 2 | pending |
| FR-026 | Each passage returned with evidence reference + revision status | M | O3,O4 | 2 | pending |
| FR-027 | Scores are ranking signals only, never presented as support | M | O4,O7 | 2 | pending |
| FR-028 | Explicit empty result below relevance floor | M | O4,O7 | 2 | pending |

### Generation and evidence attribution (Phase 3)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-030 | Answer generated via OpenRouter from retrieved passages | M | O4,O6 | 3 | pending |
| FR-031 | Answer decomposed into individual claims | M | O4 | 3 | pending |
| FR-032 | Each claim carries ≥1 evidence ref from supplied passages | M | O3,O4 | 3 | pending |
| FR-033 | Claim without ref removed or marked unverified | M | O4 | 3 | pending |
| FR-034 | Fabricated evidence references rejected | M | O3,O4 | 3 | pending |
| FR-035 | Generator's self-declared grounding is not verification | M | O5,O7 | 3 | pending |

### Verification (Phase 3)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-040 | Verification is a separate model call (claim + cited passages) | M | O5 | 3 | pending |
| FR-041 | Per-claim verdict: supported / unsupported / unclear | M | O5,O7 | 3 | pending |
| FR-042 | Unreachable judgement ⇒ response marked unverified | M | O5 | 3 | pending |
| FR-043 | Detect candidate conflicts between passages | M | O5,O7 | 3 | pending |
| FR-044 | Report conflicts with both passages; never auto-resolve | M | O5,O7 | 3 | pending |

### Revision and memory management (Phase 4; schema in Phase 1)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-050 | Chunk revision status: current / old / superseded | M | O3 | 1(schema),4 | pending |
| FR-051 | Correction ⇒ new version; prior superseded with successor link | M | O3 | 4 | pending |
| FR-052 | Correction author and timestamp recorded | M | O3 | 4 | pending |
| FR-053 | Never silently overwrite a previous version | M | O3 | 4 | pending |
| FR-054 | Reconstructable version history | M | O3 | 4 | pending |
| FR-055 | Unresolved conflict surfaced, not selected away | M | O3,O7 | 4 | pending |
| FR-056 | Authority rules only where structural and checkable | M | O3 | 4 | pending |

### Orchestration, logging, configuration (Phase 3; config foundation in Phase 0)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-060 | Fixed application-determined sequence; no model-driven branching | M | O5 | 3 | pending |
| FR-061 | Schema validation of every inter-component payload; failure = error | M | O5 | 3 | pending |
| FR-062 | Per-step logging: inputs, outputs, model id, settings, usage | M | O5,O7 | 3 | pending |
| FR-063 | Past request reconstructable from trace | M | O7 | 3 | pending |
| FR-064 | OpenRouter key server-side env only; never logged/committed/sent to browser | M | O6 | 0,3 | foundation (config + tests exist; adapter pending) |
| FR-065 | Model id is configuration, not a code constant | M | O6 | 0,3 | foundation (config + tests exist; adapter pending) |
| FR-066 | Timeouts + bounded retries with backoff on model calls | M | O6 | 3 | pending |
| FR-067 | Provider/rate-limit/timeout errors become typed failures | M | O6 | 3 | pending |

### User interface (Phase 4)

| ID | Requirement | Pri | Obj | Phase | Status |
|---|---|---|---|---|---|
| FR-070 | Submit, browse, ask, inspect evidence, correct, view status/conflicts | M | O4 | 4 | pending |
| FR-071 | Each claim linked to supporting passages | M | O4 | 4 | pending |
| FR-072 | Unverified claims marked | M | O4 | 4 | pending |
| FR-073 | Cited passage opens in source context (version, location, status) | M | O3,O4 | 4 | pending |
| FR-074 | Conflicting passages shown side by side | M | O7 | 4 | pending |
| FR-075 | Insufficient-evidence outcome states what was searched/lacking | M | O7 | 4 | pending |
| FR-076 | Any evidence reachable from an answer in one action | M | O4 | 4 | pending |

## Non-functional requirements (blueprint §3)

| ID | Requirement | Obj | Phase | Status |
|---|---|---|---|---|
| NFR-001 | Response time recorded per request (measured, not guaranteed) | O7 | 3,5 | pending |
| NFR-002 | Usable on CPU-only development hardware | O4 | all | foundation (stack chosen accordingly) |
| NFR-003 | 100% of model calls logged for cost computation | O7 | 3 | pending |
| NFR-004 | Zero secrets in repo, logs, client payloads | O6 | 0+ | foundation (.gitignore, SecretStr, tests; scanning in CI planned) |
| NFR-005 | Access control enforced server-side | O2 | 1 | pending |
| NFR-006 | Explicit degradation; every failure has a stated outcome | O4,O5 | 0+ | foundation (config fail-fast + health tests) |
| NFR-007 | Deterministic pipeline outside model calls | O7 | 2,3 | pending |
| NFR-008 | Single process, single database instance | O4 | all | confirmed (ADR-001/003/005) |
| NFR-009 | Test material synthetic/public/permissioned | O7 | 2+ | policy recorded |
| NFR-010 | Logging minimises document-text retention | O6 | 3 | policy recorded (RULES §5) |
| NFR-011 | Environment reconstructable from dependency manifest | O4 | 0 | foundation (uv.lock + package-lock.json committed) |
| NFR-012 | Documentation sufficient to install and run | O4 | 0+ | foundation (README + docs; verify each phase) |

## Success criteria (evaluation, Phase 5 — blueprint §1.5)

SC-1 claim evidence coverage · SC-2 reference resolution accuracy · SC-3 revision handling ·
SC-4 conflict reporting · SC-5 insufficient-evidence behaviour · SC-6 fair baseline comparison.
All **evaluated, not asserted**; none claimed yet (O7).

## Deferred decisions (must resolve before dependent phase closes)

| ID | Decision | Resolve by |
|---|---|---|
| TD-11 | Language model selection (candidates via feasibility checks) | Phase 3 (shortlist Phase 1–2) |
| TD-12 | Chunk size / overlap | Phase 5 measurement (initial values Phase 1) |
| TD-13 | Relevance floor | Phase 5 measurement |
| TD-14 | Passage limit | Phase 5 measurement |

## Phase 0 engineering requirements (this directive, not product scope)

| ID | Requirement | Status |
|---|---|---|
| P0-01 | Repository inspected; existing work preserved | done (see TRACKER) |
| P0-02 | Stack selected and documented with rationale | done (DECISIONS.md) |
| P0-03 | Supabase established as database platform (strategy, no prod schema) | done (ADR-001, docs/SUPABASE.md) |
| P0-04 | OpenRouter configuration strategy documented; no paid calls | done (ADR-004, docs/OPENROUTER.md) |
| P0-05 | Environment templates; secrets git-excluded | done (.env.example, .gitignore) |
| P0-06 | Control documents created and consistent | done |
| P0-07 | Quality tooling + CI configured | done |
| P0-08 | Foundation tests exist and pass | done (25 backend + 13 frontend) |
| P0-09 | Git checkpoint with clean history | done (see TRACKER for hashes) |

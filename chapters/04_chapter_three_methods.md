# CHAPTER THREE

# MATERIALS AND METHODS

This chapter sets out the materials used to develop MNEMOS and the methods by which it was built and evaluated. The system described here is the implemented system: technologies were fixed after feasibility testing and each choice is recorded as an engineering decision (Architecture Decision Records, ADR-001 to ADR-015, reproduced in summary in Appendix E). Where the implementation diverged from the approved proposal or the implementation blueprint, the divergence is stated explicitly rather than silently absorbed. No results or measured performance are reported here; those belong to Chapter Four.

## 3.1 Materials

### 3.1.1 Hardware Requirements

Development was carried out on a single Windows personal computer. MNEMOS does not train a foundation model — inference is remote and embeddings run locally on the central processor — so no graphics processor is required. Evaluation ran on the same machine as development, so latency was measured identically for both systems.

Table 3.1: Minimum and recommended development hardware

| Component | Minimum | Recommended |
|---|---|---|
| Processor | Dual-core 2.0 GHz | Quad-core 2.5 GHz |
| Memory | 8 GB RAM | 16 GB RAM |
| Storage | 20 GB free | 50 GB SSD |
| Network | Stable broadband | Stable broadband |
| GPU | Not required | Not required |

### 3.1.2 Software Requirements

Each replaceable category in the proposal was fixed during the foundation phase after feasibility checks and recorded in an ADR; Table 3.2 states the final stack.

Table 3.2: Software stack as implemented

| Category | Implemented choice | Role | Decision |
|---|---|---|---|
| Backend runtime and framework | Python 3.12, FastAPI, uv | API, ingestion, retrieval, agents, evaluation | ADR-003 |
| Database | Supabase managed PostgreSQL 17 + pgvector | Sources, versions, chunks, provenance, revisions, embeddings, traces | ADR-001, 006, 010 |
| Authentication and storage | Supabase Auth (JWT), Storage (private bucket) | Account isolation; owner-scoped files | ADR-009 |
| Embedding model | all-MiniLM-L6-v2, local (384-d) | Chunk/query embeddings | ADR-011 |
| Model access | OpenRouter (primary) + Google AI Studio, by configuration | Generation and verification models | ADR-004, 015 |
| Frontend | React 19, TypeScript 5.9 strict, Vite 7 | Submission, browsing, questioning, evidence | ADR-002 |
| Text extraction | pypdf, python-docx, native text/Markdown | Uploads to plain text | Phase 2 |
| Version control | Git (46 commits) | Reproducible checkouts | — |
| Testing | pytest; Vitest + Testing Library | Unit, integration, contract, E2E | — |
| Quality gates | ruff, mypy strict; eslint, tsc strict | Lint, format, types | — |

Two recorded divergences from the blueprint must be stated. First, ADR-001 deliberately supersedes the blueprint's self-managed PostgreSQL with Supabase's managed PostgreSQL — the same engine plus managed authentication, storage and row-level security, reducing operational burden for a single-developer project. Second, objective 6 names OpenRouter; that integration is fully implemented and tested, and ADR-015 adds Google AI Studio as a second configurable provider because the free-tier OpenRouter model could not reliably produce schema-valid output (Section 3.2.10). This divergence is submitted for supervisor confirmation.

Two architectural points follow. The embedding model is distinct from the generative model: embeddings are computed locally, so corpus text is not sent to any external service at index time. The vector index is part of the knowledge store, not a separate service: one database holds provenance and embeddings, so a single query retrieves passages and their provenance together.

### 3.1.3 Development Tools and Services

Development used Visual Studio Code, a terminal, and Chrome with developer tools; browser walkthroughs verified the interface against the live backend. Dependencies are locked (`uv.lock`, `package-lock.json`), and every schema change went through a versioned migration — five in total, including two corrective migrations after live testing exposed real defects. External runtime services are the Supabase project and the configured model provider; application logic runs in one local process.

## 3.2 Methods

### 3.2.1 Research and Development Approach

The project followed an iterative, incremental approach combining literature-grounded design with empirical evaluation: properties such as whether provenance is captured correctly, whether verification reduces unsupported claims, and whether decomposition adds cost without benefit could only be established by building and measuring the system. Development proceeded in five phases (foundation; identity and workspaces; ingestion and storage; retrieval, generation and verification; memory, orchestration and evaluation), each producing a testable increment not marked complete until its acceptance tests passed. Requirements and evaluation cases were fixed before the corresponding implementation; every requirement carries a stable identifier traced to an objective, an implementation module and at least one test naming that identifier.

### 3.2.2 Requirements Analysis

Requirements were elicited from the research questions and objectives of Chapter One and refined during feasibility testing. The register contains 72 identified requirements (functional, non-functional, schema constraints and deferred technical decisions), each tracing to an objective, a phase and at least one test. Two constraints governed the analysis: scope discipline (the proposal excludes unrestricted web browsing, model training, guaranteed factual correctness and enterprise-security claims) and testability (a requirement not checkable by an observable behaviour, an automated test or a documented inspection was rewritten until it was). Changes were recorded with their reasons in the decision log.

### 3.2.3 System Architecture

MNEMOS is a layered application of specialist components coordinated by one orchestrator (Figure 3.1). Components are *logical*: separated by responsibility and a defined interface, not by network boundary, and run in one FastAPI process against one Supabase PostgreSQL database — suited to a prototype and avoiding distributed-deployment cost. Layering is enforced in code: routes delegate to services, services to repositories; no route or agent touches the database directly.

Figure 3.1: High-Level Architecture of MNEMOS (as implemented)

The orchestrator validates the request, dispatches operations in a fixed sequence, validates each structured output, and assembles the response. Control flow is deterministic — fixed in application code, never chosen by a model at run time — keeping behaviour reproducible and model unreliability out of the control path; model judgement is confined to generating claims and assessing support. Figure 3.2 shows the question-processing sequence, including the insufficient-evidence branch that short-circuits before any model call.

Figure 3.2: Deterministic Question-Processing Sequence

Table 3.3 states each component's responsibility and interface. Evidence references are the unit of currency between components: created at ingestion, carried unchanged through retrieval and generation, consumed by verification — stable identifiers that resolve to an exact location in an exact document version.

Table 3.3: Component responsibilities and interfaces

| Component | Responsibility | Interface | Failure behaviour |
|---|---|---|---|
| Orchestrator | Validate, sequence, validate outputs, assemble | request → answer, evidence list, status | Explicit error; never a fabricated partial answer |
| Retrieval | Locate passages; attach provenance and status | query, filters, scope → ranked evidence references | Empty set with stated reason rather than silently lowered thresholds |
| Memory management | Persist sources, versions, corrections, links | document, correction → provenance records, status | Rejects invalid writes; records the attempt |
| Verification | Judge claim support | claims, cited passages → per-claim judgement, candidate conflicts | Reports inability to verify, never defaults to "supported" |
| Model adapter | Transport, normalise errors and usage | request, provider + model id, settings → output with usage | Typed timeout, rate-limit and provider errors |

### 3.2.4 Multi-Agent Design and Responsibilities

The proposal specifies a coordinating orchestrator and three specialist components; no further agents were added. Decomposition multiplies model calls and can introduce failures at handover (Barnett et al., 2024), and evidence for its comparative advantage is thin (Masterman et al., 2024), so the decomposition is a design hypothesis the evaluation tests rather than an assumed benefit. Only two operations require model judgement: retrieval is deterministic (local query embedding, search, filters) and memory management is deterministic in its write path (revision status is a database operation governed by stated rules). Generation and verification are two separate model calls routed through the adapter, which keeps most of the pipeline reproducible and makes an error attributable to a specific step. Grounded generation is an operation of the orchestrated pipeline rather than a fifth agent, preserving the approved four-component decomposition.

### 3.2.5 Knowledge Ingestion and Processing

Ingestion is deliberate: on submission the system validates file type and size (maximum 20 MiB), extracts text, records the source and segments it into chunks. Extraction normalises whitespace and encoding and preserves paragraph boundaries where the format allows; a document whose structure cannot be recovered (a scanned image without a text layer) is rejected with an explanatory message. Duplicate content is detected by a workspace-scoped SHA-256 hash and not re-ingested.

Chunking uses `paragraph-window-v1`: a 1,200-character window with 200-character overlap, splitting at paragraph and sentence boundaries so each chunk stays intelligible as evidence (ADR-012). Each chunk carries a provenance record — source identifier, ordinal, start/end character offsets, capture timestamp, revision status — with database constraints guaranteeing valid, non-duplicated offsets; offsets are recorded because a page number alone cannot locate a passage in a long document. Embeddings are computed locally with `all-MiniLM-L6-v2` (384 dimensions) and stored with the model identifier, so vectors from different models are never mixed: retrieval is model-scoped and a model change requires reindexing.

### 3.2.6 Knowledge Storage and Retrieval

The knowledge store records sources, versions, chunks, embeddings, provenance, revision links, conflicts, conversations and traces (Figure 3.3; Appendix C). Provenance sits in relational tables and embeddings in a pgvector column with an HNSW cosine index in the same database. Every table carries row-level security; the anonymous role has no grants, reads are gated by workspace membership and writes by ownership, and conversations and traces are owner-private.

Figure 3.3: Entity Relationship Diagram of the MNEMOS Knowledge Store

Retrieval combines semantic and lexical matching as a requirement: dense retrieval handles paraphrase but matches exact identifiers, names and numbers poorly (Robertson & Zaragoza, 2009), and a personal corpus contains dates, course codes and reference numbers. Two database functions — cosine vector search over the HNSW index and full-text search with `websearch_to_tsquery` ranking — are fused by reciprocal rank fusion (RRF, k = 60), which combines rankings without commensurable scores (ADR-013). A relevance floor of 0.30 and bounded count (k = 5 in evaluation) limit what passes forward; scores are ranking signals, never evidence of sufficiency (Barnett et al., 2024). Only current chunks are retrieved by default; superseded material remains reachable by explicit inspection. The set is bounded because more context does not reliably improve its use (Liu et al., 2024). Both functions are security-invoker, so row-level security applies inside the search.

### 3.2.7 Provenance and Evidence Attribution

The provenance model is a data structure, not a formatting convention. Each evidence reference records the workspace, source and version, chunk identifier, character offsets and page label, capture timestamp, and revision status at retrieval time — explaining both why a passage was returned and where it came from (Buneman, Khanna & Tan, 2001), with revision links following the temporal distinction between what a source stated and when it was recorded (Snodgrass, 1999).

Attribution is enforced at claim level: generation must emit claims each carrying evidence identifiers, and identifiers are checked against the database before use — fabricated, foreign-workspace or wrong-version references are rejected, and a claim with no resolvable evidence is marked insufficient without a model call. Citation presence and citation support require separate assessment (Gao et al., 2023; Liu et al., 2023; Min et al., 2023). Verification never relies on the generator's own assertion of groundedness, which would be circular: it is a separate call presenting each claim with the actual stored passages resolved by identifier — the model never supplies the evidence text. Provenance comes from recorded metadata and support from verification; a passage may carry perfect provenance yet fail to support its claim.

### 3.2.8 Revision, Supersession and Conflict Management

The system distinguishes four conditions. A *current* statement is contradicted by nothing and is retrievable as evidence. An *old* statement was recorded earlier, remains consistent with later material, and is retained for history. A *superseded* statement has been replaced by a later version of the same fact; it is marked, linked to its successor, and excluded from ordinary retrieval while remaining inspectable. An *unresolved conflict* arises when two sources make incompatible claims and neither supersedes the other; both remain current and the conflict is surfaced, never resolved automatically.

User corrections are revisions with an identified author and timestamp, not silent overwrites: a correction creates a new chunk version, marks the predecessor superseded and preserves the link. A database constraint forbids a superseded chunk without a successor, and no delete path exists for chunks or versions, so history survives even source removal. Conflict detection is conservative: candidates are identified during verification when passages support incompatible claims, persisted to a register with both evidence identifiers, and reported; the user resolves or dismisses each, and the decision is recorded. Authority rules apply only where structural and checkable, such as version succession within one source.

### 3.2.9 Orchestration and Agent Communication

Components communicate through structured data conforming to Pydantic schemas, validated at both ends; a response failing validation is an error, not a degraded success — structured artefacts, not unconstrained conversation, make decomposition reliable (Hong et al., 2024).

A question is processed in the fixed sequence of Figure 3.2: validate and resolve scope; retrieve and record evidence references; if nothing clears the relevance floor, return an explicit insufficient-evidence outcome with no model call; otherwise generate claim-level references, verify against database-resolved passages, and apply the verdicts by rule. The answer status is derived deterministically from verdicts, never from a model confidence score. Each step is logged as a trace record (component, operation, status, model, usage, duration), reconstructable in the interface. Failures are handled where they occur: retrieval failure is an explicit error, generation timeout is retried under a bounded policy then reported, and verification failure marks the response unverified rather than supported. The user receives a stated outcome, not a plausible paragraph of unknown status.

### 3.2.10 Model Integration through a Configurable Provider Layer

OpenRouter is an API routing and model-access layer, not a language model (OpenRouter, 2025). MNEMOS integrates through its documented API via a single adapter centralising all model access; the model identifier comes from configuration, never code, so candidates can be compared under identical application logic. Selection followed checks of availability, context length, structured-output support, pricing, rate limits and observed performance. The API key is read from a server-side environment variable, never from the repository or browser.

A recorded divergence arose during live evaluation (ADR-015). The only model accessible on the project's free OpenRouter tier (`baidu/ernie-5.5-flash-preview:free`) rate-limited aggressively and emitted schema-invalid structured output, so a fair comparison could not be completed through it (the run is retained in Chapter Four as a provider-capability finding). Rather than silently change the approved scope or pay for a model outside the zero-cost constraint, the adapter gained a provider switch: `LLM_PROVIDER=openrouter|google`. Google AI Studio exposes an OpenAI-compatible endpoint (Google, 2025), so transport, retries, error typing, usage parsing and schema enforcement are shared unchanged; only endpoint, key and model identifiers differ. OpenRouter remains the approved primary integration — implemented, tested and retained — and the comparative evaluation ran with `gemini-3.1-flash-lite` via Google, the same provider and model for both systems. Two consequences are disclosed: the divergence from objective 6 requires supervisor confirmation, and Google's free tier may use inputs for training, which is why the corpus is synthetic and the interface discloses the dependency.

The adapter supplies the reliability properties the system depends on: timeouts and bounded retries with backoff, typed provider and rate-limit errors, and per-call records of model identity, settings, timestamp and usage. Schema-bound responses are validated and malformed output rejected rather than passed to verification. Model stability cannot be assumed (Chen et al., 2024); records are retained and comparisons use a consistent configuration.

### 3.2.11 User Interaction and System Workflow

The interface supports six operations: submitting material, browsing stored knowledge, asking questions, inspecting evidence, recording corrections, and viewing revision status and conflicts. Evidence is always one action away from the answer. An answer presents each claim with its verification verdict and linked passages showing document version, character range and revision status at retrieval time; unverified claims are marked, and a control opens the execution trace. Conflicting answers show both sources and enter the conflict register; insufficient answers state that the stored knowledge does not contain an answer. Orchestrated mode runs the full pipeline; direct mode addresses one specialist through the same security and provenance boundaries. A clearly labelled baseline-RAG toggle exists for evaluation.

### 3.2.12 Security and Privacy Considerations

Security measures are proportionate to a prototype, not a certification. Authentication uses Supabase-issued JSON Web Tokens verified server-side; authorisation is enforced by row-level security on every table and re-checked in services. Uploaded files live in a private bucket with owner-scoped policies and time-limited signed URLs. Input is validated at the API boundary; database access is parameterised only and no agent can execute arbitrary SQL. Secrets live in environment variables outside version control; server-side keys never reach the browser bundle. Document content and model output are untrusted data, never instructions: prompts carry an injection warning, evidence identifiers are resolved against the database rather than trusted from model output, and a sliding-window rate limit protects the question and upload endpoints.

Inference requests send user content to an external provider, so the system sends only the passages a request requires and discloses the dependency in the interface and documentation, including the free-tier training-data caveat. Test material is synthetic. Logging records model identity, settings, usage and durations while minimising document-text retention; request-URL logging was suppressed after a review found a provider key travelling as a query parameter could reach logs.

### 3.2.13 Testing and Evaluation Methodology

Testing proceeded at four levels: 223 offline backend unit/contract tests (chunking and offset invariants, provenance, revision transitions, schema validation, conflict rules, adapter fault injection); 24 live integration tests against the hosted Supabase project, all passing (row-level-security isolation between two users and anonymous, storage privacy and signed URLs, the ingestion–retrieval–correction–revision lifecycle, conversation ownership, live model end-to-end); contract tests rejecting malformed responses; and browser end-to-end verification of every workflow including refusal and conflict cases, with mobile layouts at 390/360/768 px. Frontend tests number 53; static gates (ruff, mypy strict; eslint, tsc strict) pass. Live testing found and fixed two schema defects and a storage-upload authorisation bug, each via a reviewed migration or commit.

Evaluation compares MNEMOS with a conventional retrieval-augmented baseline using the same corpus, embedding model, passage count, language model and generation settings, omitting only claim structure, verification and revision instructions — otherwise any difference could be attributed to the model or retriever rather than the design. Both systems ran on the same machine; each run logs configuration, dataset version, git revision and timestamp.

The corpus `mnemos-eval-v1` comprises five synthetic documents about a fictional course: directly answerable facts, a fact revised by a later document (deadline extended from 5 to 12 December 2026, applied as explicit supersession), a genuinely contradicting pair (two defence notices), and absent topics. Eight evaluation questions were fixed before any run with expected behaviour, supporting documents and criteria (Table 3.4); a ninth development question was tuning-only. Expected answers are used only by the scorer, never injected into prompts.

Table 3.4: Evaluation scenarios and measures

| Scenario | Description | Primary measure | Correct outcome |
|---|---|---|---|
| Direct factual (3 cases) | Answer stated in one passage | Answer correctness; claim support | Correct answer with passage cited |
| Multi-passage (1 case) | Answer requires combining passages | Correctness; evidence completeness | Correct answer citing all required passages |
| Revised information (1 case) | Later document revises a fact | Update handling | Current value returned; earlier marked superseded |
| Conflicting sources (1 case) | Two documents make incompatible claims | Conflict handling | Conflict reported with both sources |
| Insufficient evidence (2 cases) | Topic absent from the corpus | Insufficient-evidence behaviour | Evidence stated lacking; no invented answer |

Scoring is recorded per question and per scenario, since a system can score well overall while failing exactly the scenarios that motivated the design. Answer correctness is judged against the documented criteria; behaviour correctness checks the expected behaviour (answer, abstain, report conflict, use current) independently of the answer text. Attribution is scored separately from citation presence (Rashkin et al., 2021; Gao et al., 2023; Min et al., 2023): attribution precision is the fraction of cited passages that are ground-truth relevant, evidence coverage the fraction of required passages cited. Retrieval quality is measured against ground-truth chunks (recall@k, precision@k, MRR, nDCG@k). Latency and model usage — calls, tokens, wall-clock time — are recorded for every request by both systems, because the benefit of verification is offset by additional work and the trade-off must be reported rather than assumed favourable. Results are reported as observed, including failures; the dataset is small by design and conclusions are scoped accordingly.

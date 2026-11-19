# CHAPTER THREE

# MATERIALS AND METHODS

This chapter sets out the materials required to develop MNEMOS and the methods by which it will be built and evaluated. The project is at the pre-implementation stage, so what follows describes planned procedures: specific technologies are named where the proposal permits and marked as subject to confirmation where feasibility testing is still required. No results or measured performance are reported here; those belong to Chapter Four.

## 3.1 Materials

### 3.1.1 Hardware Requirements

Development will be carried out on a single personal computer. MNEMOS does not train a foundation model — inference is obtained through an external API — so no graphics processor is required. Table 3.1 is therefore modest and supports development, local database operation, document processing and evaluation runs.

Table 3.1: Minimum and recommended development hardware

| Component | Minimum | Recommended |
|---|---|---|
| Processor | Dual-core 2.0 GHz | Quad-core 2.5 GHz |
| Memory | 8 GB RAM | 16 GB RAM |
| Storage | 20 GB free | 50 GB SSD |
| Network | Stable broadband | Stable broadband |
| GPU | Not required (inference is remote) | Not required |

Evaluation will run on the same machine as development, so latency is measured identically for both systems.

### 3.1.2 Software Requirements

Table 3.2 lists the required software. Categories marked replaceable will be fixed during Phase 0 and recorded in the final report, in keeping with the proposal's position that the stack should not be committed before it has been validated.

Table 3.2: Software requirements and roles

| Category | Specification | Role | Status |
|---|---|---|---|
| Runtime and framework | Python 3.10+, FastAPI or equivalent | Backend API, ingestion, retrieval, agents, evaluation | Replaceable |
| Database | PostgreSQL 14+ with pgvector | Sources, versions, chunks, provenance, revisions, embeddings | Replaceable |
| Embedding model | Sentence-transformer family, run locally | Chunk embeddings for semantic retrieval | Replaceable |
| Model access | OpenRouter API | Configurable language models for generation and verification | Required |
| Frontend | React or equivalent | Submission, browsing, questioning, evidence inspection | Replaceable |
| Text extraction | PDF and DOCX parsing libraries | Conversion of uploads to plain text | Replaceable |
| Version control | Git with hosted remote | Source control, reproducible checkouts | Required |
| Testing | pytest and a frontend test framework | Unit, integration, contract, end-to-end tests | Required |

Two points follow. The embedding model is distinct from the generative model: embeddings are computed locally and make semantic retrieval possible, whereas generation and verification use a model reached through OpenRouter. The vector index is a component of the knowledge store, not a separate service, so one database holds both provenance and embeddings.

### 3.1.3 Development Tools and Services

Development will use an integrated development environment with debugging and database inspection, a terminal and a browser with developer tools. Dependencies will be recorded in a manifest so the environment can be reconstructed, and schema changes applied through migration scripts rather than manual edits. The only external runtime service is OpenRouter (Section 3.2.10); all other components run locally.

## 3.2 Methods

### 3.2.1 Research and Development Approach

The project follows an iterative, incremental approach combining literature-grounded design with empirical evaluation. The design can largely be specified from existing research, but several properties — whether provenance is captured correctly, whether verification reduces unsupported claims, whether decomposition adds cost without benefit — can only be established by building and measuring the system. Development proceeds in the phases of Table 3.3, each producing a testable increment not complete until its acceptance tests pass; the architecture will be simplified where a component adds complexity without measurable benefit, as the approved scope permits. Requirements and evaluation cases are fixed before final design decisions, so the system is not shaped retrospectively around what was easiest to build.

### 3.2.2 Requirements Analysis

Requirements are elicited from the research questions and objectives of Chapter One and refined during feasibility testing. Each carries a unique identifier so it traces to an objective, an increment and at least one test. Two constraints govern the analysis: scope discipline, since the proposal excludes unrestricted web browsing, model training, guaranteed factual correctness and claims of enterprise-grade security; and testability, since a requirement that cannot be checked by an observable behaviour, an automated test or a documented inspection is rewritten until it can be. Requirements are reviewed with the supervisor before the affected increment is built, and any change recorded with its reason, since a silent change would make the final evaluation meaningless.

### 3.2.3 System Architecture

MNEMOS is a layered application of a few specialist components coordinated by one orchestrator (Figure 3.1). The architecture distinguishes *logical* components from deployed services: they are separated by responsibility and a defined interface, not by network boundary. The initial implementation runs them in one process against one database, which suits a prototype for one user or a few and avoids the cost of distributed deployment.

```mermaid
flowchart TB
    UI["USER INTERFACE<br/>submit, browse, ask, inspect evidence, correct"]
    subgraph CORE["Application Process"]
        ORC["ORCHESTRATOR<br/>interpret, plan, dispatch, validate, assemble"]
        RET["RETRIEVAL<br/>passages, evidence references, revision status"]
        MEM["MEMORY MANAGEMENT<br/>sources, versions, corrections, status"]
        VER["VERIFICATION<br/>per-claim support, candidate conflicts"]
    end
    ADP["OPENROUTER ADAPTER<br/>model id, timeouts, bounded retries, typed errors, usage logging"]
    API["OPENROUTER API<br/>routing and model-access layer, not a model"]
    LLM["SELECTED MODEL<br/>served by the provider, chosen by configuration"]
    subgraph STORE["Knowledge Store, single database"]
        KS["sources, document versions, chunks, embeddings, provenance, revision links, traces"]
    end
    UI -->|HTTP JSON| ORC
    ORC --> RET
    ORC --> MEM
    ORC --> VER
    RET --> ADP
    VER --> ADP
    ORC -->|structured records| KS
    RET -.->|read| KS
    MEM -.->|read write| KS
    ADP -->|HTTPS| API
    API --> LLM
```

The orchestrator receives a request, determines the required operations, dispatches them in sequence, validates each structured output before proceeding, and assembles the response. Control flow is deterministic — retrieval, generation and verification follow a fixed order rather than one chosen by a model at run time — which keeps behaviour reproducible across repeated evaluation and avoids importing model unreliability into the control path. Model judgement is confined to interpreting evidence and assessing support.

Table 3.4 states each component's responsibility and interface. Evidence references are the unit of currency between components: created at ingestion, carried unchanged through retrieval and generation, consumed by verification. Being a stable identifier rather than a copy of text, a reference survives the pipeline and resolves to an exact location in an exact document version when inspected.

Table 3.4: Component responsibilities and interfaces

| Component | Responsibility | Interface | Failure behaviour |
|---|---|---|---|
| Orchestrator | Interpret, plan, sequence, validate, assemble | request → answer, evidence list, status | Explicit error; never a fabricated partial answer |
| Retrieval | Locate passages; attach provenance and status | query, filters, scope → ranked evidence references | Empty set rather than silently lowered thresholds |
| Memory management | Persist sources, versions, corrections, links | document, correction → provenance records, status | Rejects invalid writes; records the attempt |
| Verification | Judge claim support | claims, cited passages → per-claim judgement, response status | Reports inability to verify, not "supported" |
| OpenRouter adapter | Transport, normalise errors and usage | request, model id, settings → output with usage | Typed timeout, rate-limit and provider errors |

### 3.2.4 Multi-Agent Design and Responsibilities

The proposal specifies a coordinating orchestrator and three specialist components; no further agents will be added. Chapter Two notes that decomposition multiplies model calls and can introduce failures at handover (Barnett et al., 2024), and that evidence for its comparative advantage is thin (Masterman et al., 2024); adding components for appearance would work against the project's own argument. The decomposition is therefore a design hypothesis, and the evaluation includes a comparison showing whether it is justified. Only two components require model judgement: retrieval is deterministic — it computes a query embedding, searches and applies filters — and memory management is deterministic in its write path, since setting a revision status is a database operation governed by stated rules. Generation and verification need a model and are routed through the adapter, which reduces cost, keeps most of the pipeline reproducible, and makes an error attributable to a specific step.

### 3.2.5 Knowledge Ingestion and Processing

Ingestion is deliberate: a user places material into a workspace and the system processes it. On submission the system validates file type and size, extracts text, records the source and segments the text into chunks. Extraction normalises whitespace and encoding and preserves paragraph boundaries where the format allows, since a chunk spanning an arbitrary byte range produces unreadable evidence; a document whose structure cannot be recovered, such as a scanned image without a text layer, is rejected with an explanatory message rather than indexed as empty content.

Chunking uses a size-bounded strategy with overlap, splitting at paragraph and sentence boundaries so each chunk stays intelligible as evidence. Size and overlap are configuration parameters, because suitable values depend on the embedding model and passage length. Each chunk receives a provenance record holding the source identifier, chunk ordinal, start and end offsets, the page or section label where available, a capture timestamp and a revision status; offsets are recorded because a page number alone cannot locate a passage in a long document. Embeddings are stored with the chunk and the embedding model version, so a chunk whose vectors came from a different model requires reindexing rather than being mixed with others.

### 3.2.6 Knowledge Storage and Retrieval

The knowledge store records sources, versions, chunks, embeddings, provenance, revision links and traces. Provenance sits in relational tables and embeddings in a vector column or index in the same database, so one query retrieves passages and returns provenance without a second lookup.

Retrieval combines semantic similarity with lexical matching. Dense retrieval suits wording that differs from the source's but handles exact identifiers, names and numbers poorly (Robertson & Zaragoza, 2009), and a personal corpus contains dates, course codes and reference numbers that must match exactly; the combination is therefore a requirement, not a refinement. Ranking scores are treated as ranking signals only, never as evidence that a passage answers the question, since similarity is a weak proxy for sufficiency (Barnett et al., 2024). Only current chunks are retrieved by default: superseded material stays reachable by explicit inspection but is excluded from ordinary retrieval, so an obsolete statement cannot be returned as current. The passages passed forward are bounded, because more context does not reliably improve its use (Liu et al., 2024).

### 3.2.7 Provenance and Evidence Attribution

The provenance model distinguishes MNEMOS from a conventional retrieval pipeline and is implemented as a data structure, not a formatting convention. Each evidence reference records the workspace, source document and version, chunk identifier, character offsets and page label, capture timestamp, and the chunk's revision status at retrieval time. The why-/where-provenance distinction (Buneman, Khanna & Tan, 2001) informs the design: the record must explain both why a passage was returned and where it came from. Revision status and version links follow the temporal distinction between what a source stated and when it was recorded (Snodgrass, 1999).

Attribution is enforced at claim level: after generation the answer is decomposed into claims and each must carry at least one evidence reference, and a claim with none is treated as unsupported and either removed or displayed as unverified. This follows the finding that citation presence and citation support are different properties requiring separate assessment (Gao et al., 2023; Liu et al., 2023; Min et al., 2023). Verification will not rely on the generating model's own assertion that its output is grounded, since that would make the check circular; judgement is requested as a separate call with the claim and its cited passages presented explicitly. Plainly, neither embeddings nor similarity scores provide provenance or factual verification: provenance comes from the recorded metadata and support from verification, and a passage may carry perfect provenance yet fail to support the claim attached to it.

### 3.2.8 Revision, Supersession and Conflict Management

The system distinguishes four conditions, with a different behaviour for each. A *current* statement has current status and is contradicted by nothing; it is retrievable and usable as evidence. An *old* statement was recorded earlier and remains consistent with later material; it stays current and is retained for history. A *superseded* statement has been replaced by a later version of the same fact within the same source, or withdrawn by a later authoritative source; it is marked, linked to its successor, and excluded from ordinary retrieval while remaining available for inspection. An *unresolved conflict* arises when two sources make incompatible claims and neither can be shown to supersede the other; both remain current and the conflict is surfaced rather than resolved.

User corrections are revisions with an identified author and timestamp, not silent overwrites. A correction creates a new version, marks the previous version superseded and preserves the link, so the history of a fact remains reconstructable and an earlier answer can be explained. Conflict detection will be conservative, since automated detection of contradiction in natural language is unreliable: candidate conflicts are identified during verification when two retrieved passages support incompatible answers to the same claim, and reported. Authority rules apply only where structural and checkable, such as version succession within one source.

### 3.2.9 Orchestration and Agent Communication

Components communicate through structured data conforming to a defined schema. Every request and result is validated against it, and a response failing validation is treated as an error rather than passed on, following the observation that structured artefacts, not unconstrained conversation, are what make decomposition reliable (Hong et al., 2024).

A question is processed in four steps: the request is validated and the workspace scope resolved; retrieval is invoked and evidence references recorded; generation is invoked with the retrieved passages and required to emit claim-level references; verification is invoked and its status applied before the response returns. Each step is logged with its inputs, outputs, model identifier, settings and usage, so a run can be reconstructed. Failures are handled where they occur: retrieval failure returns an explicit error rather than an empty answer readable as insufficient evidence, generation timeout is retried under a bounded policy then reported, and verification failure marks the response unverified. The user thus receives a stated outcome, not a plausible paragraph of unknown status.

### 3.2.10 Model Integration through OpenRouter

OpenRouter is an API routing and model-access layer, not a language model: inference is performed by the underlying providers, while OpenRouter standardises request and response formats and routes each request to the provider serving the selected model (OpenRouter, 2025). MNEMOS integrates through its documented API via an adapter centralising all model access. The model identifier is supplied through configuration rather than embedded in code, so candidate models can be compared under identical application logic; no specific model is fixed here, consistent with the proposal, and selection follows checks of availability, context length, structured-output support, pricing, rate limits and observed performance. The adapter reads the API key from a server-side environment variable, never from the repository or browser.

The adapter also supplies the reliability properties the system depends on: timeouts and bounded retries with backoff, translation of provider errors and rate limits into typed failures, and, for every call, a record of the model identifier, generation settings, timestamp and usage. Where a response must conform to a schema the adapter validates it and rejects malformed output instead of passing it to verification. Model stability cannot be assumed, since a hosted model's behaviour can change measurably over time (Chen et al., 2024); these records are retained and comparisons use a consistent configuration.

### 3.2.11 User Interaction and System Workflow

The interface supports six operations: submitting material, browsing what has been stored, asking a question, inspecting the evidence behind an answer, recording a correction, and viewing revision status and conflicts. The design principle is that evidence is always one action away from the answer, since references the user cannot open would not make attribution checkable. An answer presents each claim linked to its supporting passages, with unverified claims marked; a control opens a cited passage in the context of its source, showing document version, location and revision status. Where the status is conflicting, the competing passages are shown side by side; where it is insufficient, the interface states what was searched and what was found lacking rather than presenting an unexplained refusal.

### 3.2.12 Security and Privacy Considerations

Security measures are proportionate to a prototype and not described as certification. Access control is applied at workspace and document level, server-side, so a request cannot retrieve material outside its authorised scope. Input is validated and database access uses parameterised queries. Secrets are held in environment variables outside version control, with an example configuration file containing placeholders.

Because inference requests go to an external provider, user content leaves the local system when a model is called; the project will therefore send only the passages a request requires, avoid unnecessary personal content and disclose the dependency plainly. Test material will be synthetic, public or supplied with permission, so evaluation requires no third-party personal data, and logging will record what reproducibility and diagnosis need while minimising retention of document text, since logs are a common place for protected content to reappear.

### 3.2.13 Testing and Evaluation Methodology

Testing proceeds at four levels: unit tests for deterministic logic (chunking and offsets, provenance construction, revision transitions, schema validation, conflict rules); integration tests taking ingestion through to retrieval against a real database and confirming each passage resolves to the correct location and version; contract tests confirming components accept and produce the specified schemas and reject malformed responses; and end-to-end tests driving the interface through every workflow, including cases where correct behaviour is to report a conflict or decline to answer.

Evaluation compares MNEMOS with a conventional retrieval-augmented baseline using the same corpus, embedding model, passage count, language model and generation settings, omitting only the provenance-aware revision handling and verification. Holding these constant is necessary, since otherwise any observed difference could be attributed to the model or retriever rather than the design under test. Both systems run on the same machine and each run is logged with its configuration.

The corpus will be a documented collection of sample documents containing material that is directly answerable, spread across several passages, at least one fact revised by a later document, at least one contradicting pair, and topics the corpus does not cover. Questions are written against it, each with an expected answer, supporting passages and a scoring criterion (Table 3.5).

Table 3.5: Evaluation scenarios and measures

| Scenario | Description | Primary measure | Correct outcome |
|---|---|---|---|
| Direct factual | Answer stated in one passage | Answer correctness; claim support | Correct answer with passage cited |
| Multi-passage | Answer requires combining passages | Correctness; evidence completeness | Correct answer citing all required passages |
| Revised information | Later document revises a fact | Update handling | Current value returned; earlier marked superseded |
| Conflicting sources | Two documents make incompatible claims | Conflict handling | Conflict reported with both sources |
| Insufficient evidence | Topic absent from the corpus | Insufficient-evidence behaviour | Evidence stated lacking; no invented answer |

Scoring is recorded per question and per scenario, not only as an aggregate, since a system can score well overall while failing exactly the scenarios that motivated the design. Answer correctness is judged against the expected answer by a documented rubric calibrated on a sample scored twice. Evidence attribution is scored by whether each cited passage genuinely supports its claim, assessed separately from whether a citation is present (Rashkin et al., 2021; Gao et al., 2023; Min et al., 2023). Reference-free metrics are a secondary measure but depend on a model as judge and are treated as indicative only (Es et al., 2024).

Latency and model usage are recorded for every request by both systems — model calls, tokens consumed, wall-clock time — because the expected benefit of provenance handling and verification is offset by additional work, and the trade-off must be reported rather than assumed favourable. Test-set size, rubric and acceptance criteria will be finalised with the supervisor before evaluation begins. Results will be reported as observed, including failures; no performance figures or user evaluations appear here, because no measurement has yet taken place.

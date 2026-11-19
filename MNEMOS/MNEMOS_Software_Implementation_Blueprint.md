# MNEMOS Software Implementation Blueprint

**Project:** Design and Implementation of a Provenance-Aware Multi-Agent Personal Knowledge Management and Memory System (MNEMOS)

**Author:** Muhammad Auwal Muhammad
**Matriculation Number:** MAAUN/23/SWE/0072
**Programme:** B.Sc. Software Engineering
**Institution:** Maryam Abacha American University of Nigeria (MAAUN), Kano
**Document type:** Engineering implementation specification
**Version:** 1.0
**Date:** November 2026

---

## 0. Status, Scope and Reading Guide

### 0.1 Purpose of this document

This blueprint translates the academic design in Chapter Three of the project report into an engineering specification detailed enough to build from. Chapter Three states *what* the system does and *why*; this document states *how* the software will be structured, what each component must accept and return, what the data record must contain, and in what order the work will be carried out.

### 0.2 Binding status of each section

Every section carries one of three status labels:

| Label | Meaning |
|---|---|
| **SPECIFIED** | Fixed by the approved proposal or Chapter Three. Changing it requires a documented change to the project scope. |
| **PROPOSED — SUBJECT TO IMPLEMENTATION CONFIRMATION** | A design decision made here to make the work buildable. Expected to be confirmed or replaced during Phase 0 feasibility checks and then recorded in the final report. |
| **DEFERRED** | Deliberately not decided yet. Must be resolved before the dependent increment is closed. |

This labelling follows the position taken in the approved proposal: the project does not commit to a specific technology or model before feasibility has been checked. Where this document names a concrete tool (for example PostgreSQL with `pgvector`), that naming is **PROPOSED** unless stated as **SPECIFIED**.

### 0.3 Integrity constraints carried over from Chapter Three

The following are fixed and are not open to implementation-driven reinterpretation:

1. **Four components only.** One orchestrator plus Retrieval, Memory Management and Verification. No additional agents will be added.
2. **OpenRouter is a routing and model-access layer, not a model.** No specific language model is selected in advance.
3. **Similarity is not verification.** Embedding similarity and retrieval scores must never be presented to the user as evidence that a claim is supported.
4. **Four revision conditions.** Current, old, superseded, unresolved conflict.
5. **Deterministic control flow.** The orchestrator's sequence is fixed by the application; a model does not choose the control path at run time.
6. **Claims must carry evidence references.** A claim with no evidence reference is unsupported and is either removed or displayed as unverified.
7. **No fabricated results.** No accuracy figure, benchmark score or user evaluation appears in this blueprint. All such numbers are produced only by the evaluation described in Section 10.
8. **Explicit failure over plausible silence.** Every failure path returns a stated outcome.
9. **Scope exclusions.** No unrestricted web browsing, no foundation-model training, no guarantee of factual correctness, no claim of enterprise-grade security.

### 0.4 Document map

| Section | Content |
|---|---|
| 1 | Product definition, users, jobs, success criteria |
| 2 | Functional requirements (FR-001 onward) |
| 3 | Non-functional requirements |
| 4 | System architecture, including deployment view |
| 5 | Data model and database schema |
| 6 | Component and agent contracts |
| 7 | Core workflows |
| 8 | Technology decisions and their status |
| 9 | Testing strategy |
| 10 | Evaluation plan and measures |
| 11 | Phased roadmap (Phase 0–8) |
| 12 | Engineering standards |
| 13 | Risk register |
| 14 | Definition of done |

---

## 1. Product Definition

### 1.1 Problem statement

Personal knowledge work produces a growing body of documents — course notes, lecture slides, reference papers, meeting notes, personal records — that a person accumulates but cannot reliably use later. Conventional retrieval-augmented assistants address part of this: they locate text that is semantically similar to a question and summarise it. Three failures remain and are the reason this system exists.

**First, an answer arrives without checkable provenance.** The user is told *what* the source material says but not *where* it says it, at what location, in which document version. The assertion cannot be inspected.

**Second, and more serious, a summary cannot show that it is supported.** A fluent paragraph may contain claims no retrieved passage supports. Retrieval similarity is a weak proxy for evidential sufficiency: text can be superficially related to a question while failing to answer it.

**Third, personal knowledge changes over time.** A fact recorded last semester may have been corrected since. A pipeline that treats all stored passages as equally current will return an obsolete statement as though it were still true, and can present two incompatible statements as though they agreed.

MNEMOS addresses these three failures directly: evidence is attached to every claim and is inspectable; support is assessed by a separate verification step rather than assumed from retrieval; and each passage carries a revision status so that superseded material is not returned as current.

### 1.2 Product vision

A single-user research and study workspace in which the user deposits their own documents and later asks questions of them, receiving answers whose every claim is linked to a specific passage in a specific document version, whose conflicting or outdated sources are surfaced rather than hidden, and whose unverifiable claims are marked as such.

### 1.3 Primary user and jobs

The primary user is a student or researcher managing a personal corpus. The jobs are:

| Job | Trigger | Desired outcome |
|---|---|---|
| J1 — Capture | Material arrives (lecture slide, paper, note) | The document is stored, indexed and retrievable |
| J2 — Ask | A question arises while studying | A direct answer, or an explicit statement that the corpus does not contain one |
| J3 — Check | The user doubts or must cite an answer | The exact passage and its location can be opened |
| J4 — Correct | The user finds an error or a newer fact | The correction is recorded as a new version, not a silent overwrite |
| J5 — Distinguish current from historical | The user needs to know which statement is live | Current, old, superseded and conflicting material are distinguishable |
| J6 — Audit | The user wants to know what the system did | The steps, evidence, model used and outcome of a past request are recoverable |

### 1.4 What MNEMOS is not

State this explicitly because each exclusion has been used to over-claim in comparable systems:

- It is **not** a web search engine. It answers only from the user's corpus.
- It is **not** a general assistant. Questions unrelated to the corpus receive an insufficient-evidence response, not an answer from the model's parametric knowledge.
- It is **not** a verification oracle. Verification assesses whether a claim is supported *by the cited passages*. It does not establish that a source is itself correct.
- It is **not** a multi-tenant or enterprise system. Access control is workspace-scoped and proportionate to a prototype.
- It is **not** a trained model. No model is fine-tuned or trained.

### 1.5 Success criteria

The system is considered to have demonstrated its value if, under the evaluation of Section 10:

| ID | Criterion | Evidence |
|---|---|---|
| SC-1 | Every claim in every answer carries at least one resolvable evidence reference, or is marked unverified | Automated check over the evaluation set |
| SC-2 | Every evidence reference resolves to an existing chunk at an accurate offset in a stated document version | Automated resolution test over all references produced |
| SC-3 | A fact revised by a later document is returned at its current value, with the earlier value marked superseded | Revised-information scenario |
| SC-4 | Two contradictory sources produce a reported conflict containing both sources, not a silent selection | Conflicting-sources scenario |
| SC-5 | A question outside the corpus produces an insufficient-evidence response with no invented answer | Insufficient-evidence scenario |
| SC-6 | MNEMOS and the baseline are compared on the same corpus, model and settings, and the difference (including the additional cost) is reported | Evaluation results chapter |

SC-1 through SC-6 are evaluated, not asserted. No value is claimed here in advance.

---

## 2. Functional Requirements

Identifier scheme: `FR-nnn`. Each requirement states a single testable behaviour, its rationale, and the verification that decides whether it is met. Priority: **M** = must have for a defensible prototype; **S** = should have; **C** = could have if time permits.

### 2.1 Workspace and access

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-001 | The system shall allow a user to create, list and select a workspace. | M | API test; UI test |
| FR-002 | All document, chunk, question and trace records shall be scoped to exactly one workspace. | M | Schema constraint test; cross-workspace access attempt returns no rows |
| FR-003 | The system shall reject any request that attempts to read or write material outside the requesting user's authorised workspaces, with the check enforced server-side. | M | Negative test issuing a forged workspace identifier |
| FR-004 | The system shall record, for each workspace, its creation time and owner. | S | Schema inspection |

### 2.2 Ingestion

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-010 | The system shall accept document submission in PDF, DOCX and plain-text formats. | M | Ingestion test per format |
| FR-011 | The system shall validate file type and size before processing and shall reject unsupported or oversized files with an explanatory message. | M | Negative tests |
| FR-012 | The system shall extract text and normalise whitespace and character encoding. | M | Unit test on fixture documents |
| FR-013 | The system shall preserve paragraph boundaries where the source format allows. | M | Unit test asserting paragraph count and order |
| FR-014 | The system shall reject a document from which no text can be recovered, rather than indexing empty content. | M | Scanned-image PDF fixture rejected with message |
| FR-015 | The system shall segment extracted text into chunks using a size-bounded strategy with overlap, preferring paragraph and sentence boundaries. | M | Unit test on boundary placement |
| FR-016 | The system shall record, for every chunk, the source identifier, chunk ordinal, start and end character offsets, page or section label where available, capture timestamp and revision status. | M | Schema and integration test; offset reconstruction test |
| FR-017 | The system shall store, for every chunk, its embedding together with the identifier and version of the embedding model that produced it. | M | Schema inspection |
| FR-018 | The system shall mark a chunk for reindexing when its embedding was produced by a different embedding model than the currently configured one, and shall not mix incomparable vectors in one similarity search. | M | Integration test after changing configured model |
| FR-019 | The system shall record a source-level record for each submitted document, including its filename, media type, submission time and document version. | M | Schema inspection |

### 2.3 Retrieval

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-020 | The system shall retrieve passages by combining semantic similarity with lexical matching. | M | Integration test; both signals demonstrably influence ranking |
| FR-021 | The system shall support exact matching of identifiers, names, dates and numbers, so that such queries are not defeated by semantic-only ranking. | M | Query fixture with a course code and a date |
| FR-022 | The system shall restrict retrieval to the requested workspace. | M | Negative test across workspaces |
| FR-023 | The system shall exclude superseded chunks from ordinary retrieval. | M | Revised-information scenario |
| FR-024 | The system shall make superseded chunks reachable by an explicit inspection or revision query. | M | Inspection test |
| FR-025 | The system shall bound the number of passages passed to generation, using a configured limit. | M | Trace inspection |
| FR-026 | The system shall return, with each retrieved passage, its evidence reference and its revision status. | M | Contract test |
| FR-027 | The system shall treat retrieval scores as ranking signals only and shall never present a score to the user as evidence of support. | M | UI and response-payload inspection |
| FR-028 | The system shall return an explicit empty result when nothing meets the configured relevance floor, rather than silently lowering the floor. | M | Insufficient-evidence scenario |

### 2.4 Generation and evidence attribution

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-030 | The system shall generate an answer from the retrieved passages through a model reached via OpenRouter. | M | Integration test |
| FR-031 | The system shall require the generated answer to be decomposed into individual claims. | M | Contract test on the generation schema |
| FR-032 | The system shall require each claim to carry at least one evidence reference drawn from the passages supplied to the model. | M | Automated SC-1 check |
| FR-033 | The system shall treat a claim with no evidence reference as unsupported and shall either remove it or display it marked as unverified. | M | Negative test with a claim lacking a reference |
| FR-034 | The system shall reject an evidence reference that does not correspond to a supplied passage. | M | Negative test with a fabricated chunk identifier |
| FR-035 | The system shall not accept the generating model's own statement that its output is grounded as sufficient verification. | M | Design inspection; verification issued as a separate call |

### 2.5 Verification

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-040 | The system shall issue verification as a separate model call in which the claim and its cited passages are presented explicitly. | M | Trace inspection |
| FR-041 | The system shall return a per-claim verification outcome of supported, unsupported or unclear. | M | Contract test |
| FR-042 | The system shall mark the whole response as unverified where verification cannot reach a judgement. | M | Forced-failure test |
| FR-043 | The system shall identify candidate conflicts when two retrieved passages support incompatible answers to the same claim. | M | Conflicting-sources scenario |
| FR-044 | The system shall report a candidate conflict with both passages rather than resolving it automatically. | M | Conflicting-sources scenario |

### 2.6 Revision and memory management

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-050 | The system shall record every stored chunk with a revision status of current, old or superseded. | M | Schema inspection |
| FR-051 | The system shall create a new version, and mark the previous version superseded with a link to its successor, when a user records a correction. | M | Revision test |
| FR-052 | The system shall record the author and timestamp of every correction. | M | Schema inspection |
| FR-053 | The system shall never silently overwrite a previous version. | M | Test asserting the prior row survives |
| FR-054 | The system shall retain a reconstructable version history for any fact that has been corrected. | M | History query test |
| FR-055 | The system shall surface an unresolved conflict rather than selecting one of the conflicting sources. | M | Conflicting-sources scenario |
| FR-056 | The system shall apply authority rules only where they are structural and checkable, such as version succession within a single source. | M | Design inspection; conflict-rule unit tests |

### 2.7 Orchestration, logging and configuration

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-060 | The orchestrator shall execute retrieval, generation and verification in a fixed sequence determined by the application. | M | Trace inspection; no model-driven branching |
| FR-061 | The system shall validate every inter-component request and response against its schema and treat a validation failure as an error. | M | Contract tests |
| FR-062 | The system shall log, for each step of each request, the inputs, outputs, model identifier, generation settings and usage. | M | Trace inspection |
| FR-063 | The system shall record sufficient information for a past request to be reconstructed. | M | Replay test from trace |
| FR-064 | The system shall read the OpenRouter API key from a server-side environment variable and shall never log, store in the repository, or transmit it to the browser. | M | Secret-scanning test; log inspection |
| FR-065 | The system shall expose the model identifier as configuration rather than as a code constant. | M | Configuration change test with no code edit |
| FR-066 | The system shall apply timeouts and bounded retries with backoff to model calls. | M | Injected-latency test |
| FR-067 | The system shall translate provider errors, rate limits and timeouts into explicit typed failures. | M | Fault-injection tests |

### 2.8 User interface

| ID | Requirement | Pri | Verification |
|---|---|---|---|
| FR-070 | The interface shall support submitting material, browsing what is stored, asking a question, inspecting the evidence behind an answer, recording a correction, and viewing revision status and conflicts. | M | End-to-end tests per operation |
| FR-071 | The interface shall present each claim linked to its supporting passages. | M | UI inspection |
| FR-072 | The interface shall mark any claim that is unverified. | M | UI inspection |
| FR-073 | The interface shall open a cited passage in the context of its source, showing the document version, location and revision status. | M | End-to-end test |
| FR-074 | The interface shall present competing passages side by side when the status is conflicting. | M | Conflicting-sources scenario |
| FR-075 | The interface shall state what was searched and what was found lacking when the outcome is insufficient evidence. | M | Insufficient-evidence scenario |
| FR-076 | The interface shall reach any evidence from an answer in a single action. | M | UI walkthrough |

---

## 3. Non-Functional Requirements

| ID | Requirement | Target | Verification |
|---|---|---|---|
| NFR-001 | Query response time on the evaluation corpus, excluding provider latency beyond the system's control, shall be recorded for every request. | Measured and reported, not guaranteed | Trace analysis |
| NFR-002 | The system shall remain usable on the hardware specified in Chapter Three, Table 3.1, with no graphics processor. | Verified on the development machine | Manual verification |
| NFR-003 | Model usage shall be logged per request so cost per answered question can be computed. | 100% of calls logged | Trace inspection |
| NFR-004 | Secrets shall not appear in the repository, logs or client payloads. | Zero occurrences | Automated scan |
| NFR-005 | Access control shall be enforced server-side. | Client cannot bypass | Negative tests |
| NFR-006 | The system shall degrade explicitly, never silently: any failure produces a stated outcome. | 100% of forced-failure tests | Fault injection |
| NFR-007 | The pipeline outside model calls shall be deterministic: identical inputs produce identical retrieval and identical provenance records. | Reproducible | Repeated-run test |
| NFR-008 | The system shall run as a single process against a single database instance. | Deployed as specified | Deployment inspection |
| NFR-009 | Test material shall be synthetic, public or supplied with permission; no third-party personal data shall be used. | Zero third-party personal records | Corpus review |
| NFR-010 | Logging shall minimise retention of document text while retaining what reproducibility and diagnosis require. | Reviewed field by field | Log schema review |
| NFR-011 | The environment shall be reconstructable from a dependency manifest. | Clean checkout builds | Build test |
| NFR-012 | The application shall be documented sufficiently for a reader to install and run it. | README plus setup verification | Documentation review |

---

## 4. System Architecture

**Status: SPECIFIED** (components and separation), **PROPOSED** (deployment form).

### 4.1 Logical decomposition

Part 1 of this document follows the fixed structure of Chapter Three, Section 3.2.3: one orchestrator and three specialist components. Components are separated by **responsibility and interface**, not by network boundary. The initial implementation runs them in one process against one database.

```mermaid
flowchart TB
    UI["USER INTERFACE<br/>submit, browse, ask, inspect evidence, correct"]
    ORC["ORCHESTRATOR<br/>interpret, plan, dispatch, validate, assemble"]
    RET["RETRIEVAL<br/>passages, evidence references, revision status"]
    MEM["MEMORY MANAGEMENT<br/>sources, versions, corrections, status"]
    VER["VERIFICATION<br/>per-claim support, candidate conflicts"]
    ADP["OPENROUTER ADAPTER<br/>model id, timeouts, bounded retries, typed errors, usage logging"]
    API["OPENROUTER API<br/>routing and model-access layer, not a model"]
    LLM["SELECTED MODEL<br/>served by the provider, chosen by configuration"]
    subgraph STORE["Knowledge Store - single database"]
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

Rendered as Figure 3.1 in `MNEMOS_Chapters_1_2_3_Complete.docx` (image: `assets/mermaid/figure_3_1.png`).

### 4.2 Component responsibilities

| Component | Responsibility | Interface | Failure behaviour |
|---|---|---|---|
| Orchestrator | Interpret the request, determine required operations, dispatch in fixed sequence, validate each structured output, assemble the response, apply the verification status | request -> answer, evidence list, status | Explicit error; never a fabricated partial answer |
| Retrieval | Locate passages within the workspace; attach evidence reference and revision status; combine semantic and lexical ranking | query, filters, scope -> ranked evidence references | Return an empty set rather than silently lowering the relevance floor |
| Memory Management | Persist sources, versions, chunks, corrections and revision links; enforce status transitions | document or correction -> provenance records, status | Reject an invalid write and record the attempt |
| Verification | Assess whether each claim is supported by its cited passages; identify candidate conflicts | claims + cited passages -> per-claim judgement, response status | Report inability to verify, never default to "supported" |
| OpenRouter Adapter | Transport, request/response normalisation, timeout and retry policy, typed errors, usage logging | request, model id, settings -> output with usage | Typed timeout, rate-limit and provider errors |
| Knowledge Store | Durable storage of provenance and embeddings in one database | SQL and vector queries | Transactional rollback; no partial provenance |

### 4.3 Why control flow is deterministic

The orchestrator does not ask a model which component to call next. The sequence `validate -> retrieve -> generate -> verify -> apply status` is written in application code. Three consequences motivate this:

1. **Reproducibility.** The same request must be re-runnable under identical conditions during evaluation. Model-chosen branching would make repeated runs incomparable.
2. **Testability.** Each step can be unit- and contract-tested independently, including its failure path.
3. **Attributability.** If a response is wrong, the failing step can be identified from the trace. With model-driven routing, an error cannot be localised.

Model judgement remains, but is confined to two places: interpreting evidence (generation) and assessing support (verification).

### 4.4 Deployment view

**PROPOSED — SUBJECT TO IMPLEMENTATION CONFIRMATION**

| Element | Proposal |
|---|---|
| Process model | One application process serving the API and the built frontend |
| Database | One PostgreSQL instance with the `vector` extension |
| Migration | Versioned migration scripts applied at startup or by command |
| Configuration | Environment variables; one example file with placeholders |
| External dependency | One: the OpenRouter API over HTTPS |
| Local dependency | One embedding model loaded in-process |

The deployment is deliberately single-process. Distributing the components would add operational cost and new failure modes without serving any requirement in Section 2, since the prototype serves one user or a few.

---

## 5. Data Model and Database Schema

**Status: PROPOSED — SUBJECT TO IMPLEMENTATION CONFIRMATION.** Column names may change; the *information content* of each record is SPECIFIED by FR-016, FR-017 and FR-050–FR-055.

### 5.1 Entity overview

```
workspace 1---n source 1---n document_version 1---n chunk 1---1 embedding
                                                        |
                                              revision_link (chunk -> chunk)
workspace 1---n interaction 1---n step
```

### 5.2 Tables

**workspace**

| Column | Type | Notes |
|---|---|---|
| id | uuid, PK | |
| owner_id | uuid | |
| name | text | |
| created_at | timestamptz | FR-004 |

**source** — one per submitted document

| Column | Type | Notes |
|---|---|---|
| id | uuid, PK | FR-019 |
| workspace_id | uuid, FK to workspace | FR-002 |
| filename | text | |
| media_type | text | |
| submitted_at | timestamptz | capture timestamp |
| current_version_id | uuid, FK to document_version | the live version |

**document_version** — one per version of a source

| Column | Type | Notes |
|---|---|---|
| id | uuid, PK | |
| source_id | uuid, FK to source | |
| version_number | integer | monotonic within a source |
| created_at | timestamptz | |
| superseded_by | uuid, FK to document_version, nullable | version succession within a source |

**chunk** — the unit of retrieval and of evidence

| Column | Type | Notes |
|---|---|---|
| id | uuid, PK | the evidence reference target |
| document_version_id | uuid, FK to document_version | exact version, not just the source |
| ordinal | integer | position within the document |
| start_offset | integer | FR-016 |
| end_offset | integer | FR-016 |
| page_label | text, nullable | where the format allows |
| content | text | the passage text |
| capture_ts | timestamptz | |
| revision_status | enum(current, old, superseded) | FR-050 |
| superseded_by_chunk | uuid, FK to chunk, nullable | link to successor |

**embedding**

| Column | Type | Notes |
|---|---|---|
| chunk_id | uuid, PK, FK to chunk | |
| model_id | text | FR-017 |
| model_version | text | FR-017 |
| dimensions | integer | |
| vector | vector(n) | similarity search |

**interaction** and **step** — the trace

| Column | Type | Notes |
|---|---|---|
| interaction.id | uuid, PK | one per question |
| interaction.workspace_id | uuid, FK | |
| interaction.question | text | |
| interaction.created_at | timestamptz | |
| interaction.status | enum(supported, partly_supported, unsupported, unverified, insufficient_evidence, conflict, error) | response-level outcome |
| step.id | uuid, PK | one per pipeline step |
| step.interaction_id | uuid, FK | |
| step.name | enum(validate, retrieve, generate, verify) | FR-060 |
| step.inputs | jsonb | FR-062 |
| step.outputs | jsonb | FR-062 |
| step.model_id | text, nullable | null for deterministic steps |
| step.settings | jsonb, nullable | generation settings |
| step.usage | jsonb, nullable | tokens and call count |
| step.duration_ms | integer | latency |

### 5.3 Evidence reference

The evidence reference is the unit of currency between components. It is a **stable identifier**, not a copy of text, so it survives the pipeline and resolves to an exact location in an exact version.

```json
{
  "ref_id": "ev_7f3a1c",
  "workspace_id": "uuid",
  "source_id": "uuid",
  "source_filename": "lecture_04_slides.pdf",
  "document_version_id": "uuid",
  "version_number": 2,
  "chunk_id": "uuid",
  "ordinal": 14,
  "page_label": "p. 7",
  "start_offset": 4212,
  "end_offset": 4630,
  "capture_ts": "2026-11-04T10:22:31Z",
  "revision_status_at_retrieval": "current"
}
```

`revision_status_at_retrieval` records the status as it stood at retrieval time, not as it stands now, so a historical answer can be explained even after the passage is superseded.

### 5.4 Schema constraints that carry requirements

| Constraint | Requirement enforced |
|---|---|
| Chunk workspace is derived from, and checked against, the parent source workspace | FR-002 |
| `CHECK (start_offset >= 0 AND end_offset > start_offset)` | offset validity |
| `UNIQUE (document_version_id, ordinal)` | no duplicate chunk positions |
| `UNIQUE (document_version_id, start_offset, end_offset)` | no overlapping duplicates |
| `revision_status = 'superseded'` implies `superseded_by_chunk IS NOT NULL` | FR-051 |
| `embedding.dimensions` recorded and compared with the configured model | FR-018 |
| No delete path for chunk or document_version in the application layer | FR-053 |

---

## 6. Component and Agent Contracts

**Status: SPECIFIED** (behaviour), **PROPOSED** (exact field names).

Every contract is validated with a schema check at both ends. A validation failure is an error, not a degraded success (FR-061).

### 6.1 Retrieval component

**Input**

```json
{
  "workspace_id": "uuid",
  "query": "text",
  "limit": 8,
  "filters": { "include_superseded": false }
}
```

**Output**

```json
{
  "results": [
    {
      "evidence": { "ev": "reference object as in 5.3" },
      "content": "passage text",
      "score_semantic": 0.82,
      "score_lexical": 0.65,
      "combined_rank": 1
    }
  ],
  "searched": { "chunks_considered": 431, "relevance_floor": 0.30 },
  "empty_reason": null
}
```

**Rules**

- Results are ordered by combined rank. The `score_*` fields are for diagnosis only and are never surfaced to the user as evidence of support (FR-027).
- `revision_status = superseded` is excluded unless `filters.include_superseded` is true (FR-023, FR-024).
- If no chunk meets the relevance floor, `results` is empty and `empty_reason` is populated (FR-028).
- `limit` is bounded; a request above the configured maximum is rejected, not silently clamped (FR-025).

### 6.2 Generation component

**Input**: retrieved passages with their evidence references, the user question, and the generation settings.

**Output**

```json
{
  "claims": [
    {
      "claim_id": "c1",
      "text": "the claim as a single assertion",
      "evidence_ref_ids": ["ev_7f3a1c"]
    }
  ],
  "declined": false,
  "decline_reason": null
}
```

**Rules**

- Each claim must carry at least one `evidence_ref_id` present in the supplied set (FR-032, FR-034).
- A claim whose `evidence_ref_ids` is empty is retained only in order to be marked unverified, or is dropped (FR-033).
- If the supplied passages do not answer the question, the component sets `declined = true` with a reason and produces no claims (FR-075, SC-5).
- The component does not assert that its own output is grounded; that judgement belongs to verification (FR-035).

### 6.3 Verification component

**Input**: the list of claims, each with the text of its cited passages.

**Output**

```json
{
  "judgements": [
    { "claim_id": "c1", "verdict": "supported", "reason": "passage states it directly" },
    { "claim_id": "c2", "verdict": "unsupported", "reason": "passage is about a different deadline" }
  ],
  "response_status": "partly_supported",
  "candidate_conflicts": [
    {
      "claim_id": "c3",
      "evidence": ["ev_9a11", "ev_22bc"],
      "description": "Two sources state different deadlines for the same submission."
    }
  ]
}
```

**Rules**

- `verdict` is one of `supported`, `unsupported`, `unclear` (FR-041).
- Where a verdict cannot be reached it is `unclear`, and the response is marked unverified (FR-042).
- `candidate_conflicts` is populated only when two retrieved passages support incompatible answers to the same claim (FR-043, FR-044).
- The component never resolves a conflict by selecting a source; it reports (FR-055).

### 6.4 Memory management component

| Operation | Input | Effect | Requirements |
|---|---|---|---|
| store_document | source metadata, version, chunks, embeddings | Inserts source, version and chunks with status current | FR-010 to FR-019 |
| record_correction | target chunk, corrected text, author, timestamp | Creates a new version and marks the prior superseded with a link | FR-051, FR-052 |
| mark_old | chunk id | Sets status old while the chunk remains usable | FR-050 |
| record_conflict | claim id, evidence refs | Records an unresolved conflict, both sources retained as current | FR-055 |
| history | chunk id or fact key | Returns the ordered version chain | FR-054 |

All write operations are transactional. A correction that fails part-way leaves the prior version intact and current.

### 6.5 OpenRouter adapter

| Concern | Behaviour | Requirement |
|---|---|---|
| Configuration | Model identifier read from configuration, never a code constant | FR-065 |
| Authentication | API key from a server-side environment variable, never returned to the client | FR-064, NFR-004 |
| Timeouts | Per-call timeout; expiry raises a typed error | FR-066 |
| Retries | Bounded retries with backoff, for retryable failures only | FR-066 |
| Error translation | Provider and rate-limit errors become typed failures | FR-067 |
| Schema validation | Responses that must conform to a schema are validated; malformed output is rejected | FR-061 |
| Logging | Model id, settings, timestamp and usage recorded per call | FR-062, NFR-003 |
| Model stability | The exact model identifier used is recorded, because a hosted model's behaviour can change over time | NFR-007 |

---

## 7. Core Workflows

**Status: SPECIFIED**

### 7.1 W1 — Ingest a document

| Step | Action | Requirement | On failure |
|---|---|---|---|
| 1 | Validate file type and size | FR-011 | Reject with explanation |
| 2 | Extract text and normalise encoding | FR-012 | Reject with explanation |
| 3 | Check structure is recoverable | FR-014 | Reject; never index empty content |
| 4 | Chunk with overlap at boundaries | FR-015 | Abort transaction |
| 5 | Build provenance per chunk | FR-016 | Abort transaction |
| 6 | Embed and store with model id | FR-017 | Abort transaction |
| 7 | Mark stale-embedding chunks for reindex | FR-018 | Record and continue |
| 8 | Commit and report chunk count, pages, model used | FR-019 | Abort transaction |

### 7.2 W2 — Ask a question

| Step | Action | Requirement | Outcome |
|---|---|---|---|
| 1 | Validate request and resolve workspace scope | FR-060 | Refuse if out of scope |
| 2 | Retrieve passages | FR-020 to FR-028 | Empty results produce `insufficient_evidence`; stop |
| 3 | Generate claims with evidence refs | FR-030 to FR-034 | A decline produces `insufficient_evidence`; stop |
| 4 | Verify each claim separately | FR-040 to FR-044 | Conflicts produce `conflict`; unclear verdicts produce `unverified` |
| 5 | Set response status | FR-033, FR-042 | supported, partly_supported, unsupported, unverified, conflict or insufficient_evidence |
| 6 | Log every step and return | FR-062, FR-063 | Trace retained |

### 7.3 W3 — Inspect the evidence behind a claim

| Step | Action | Requirement |
|---|---|---|
| 1 | Resolve the evidence reference | FR-073 |
| 2 | Open the source at the recorded version and offsets | FR-073 |
| 3 | Show page label, revision status and capture time | FR-073 |
| 4 | If superseded, show the successor; if conflicting, show both passages | FR-074 |

### 7.4 W4 — Record a correction

| Step | Action | Requirement |
|---|---|---|
| 1 | Capture author and timestamp | FR-052 |
| 2 | Validate the target exists within the workspace | FR-003 |
| 3 | Create a new document version | FR-051 |
| 4 | Insert corrected chunk with status current | FR-051 |
| 5 | Mark the prior chunk superseded and link it to its successor | FR-051 |
| 6 | Retain the prior version; never delete it | FR-053 |
| 7 | Confirm the history remains queryable | FR-054 |

### 7.5 W5 — Unresolved conflict

| Step | Action | Requirement |
|---|---|---|
| 1 | Retrieval returns two passages making incompatible claims | FR-043 |
| 2 | Generation emits both as separate claims | FR-032 |
| 3 | Verification flags candidate conflicts | FR-044 |
| 4 | Response status becomes conflict | FR-044 |
| 5 | Interface presents both passages side by side, choosing neither | FR-055, FR-074 |

### 7.6 Failure paths

| Failure | System behaviour | Requirement |
|---|---|---|
| Invalid file type or size | Rejection with an explanatory message | FR-011 |
| Document with no extractable text | Rejection, not empty indexing | FR-014 |
| No passage meets the relevance floor | Insufficient evidence, stating what was searched | FR-028 |
| Model timeout after bounded retries | Typed error reported to the user | FR-066, FR-067 |
| Malformed model output | Rejected by schema validation and reported as an error | FR-061 |
| Verification inconclusive | Response marked unverified | FR-042 |
| Cross-workspace request | Refused, with no rows returned | FR-003 |

Every path returns a stated outcome. No path returns a plausible paragraph of unknown status.

---
## 8. Technology Decisions

**Status: PROPOSED — SUBJECT TO IMPLEMENTATION CONFIRMATION** unless marked otherwise.

The approved proposal deliberately does not commit to a specific technology or model; the stack is fixed after feasibility checks and recorded in the final report. The table below therefore states *what the choice must satisfy*, then names a candidate implementation to make the work concrete.

### 8.1 Decision register

| ID | Decision | Required property | Candidate | Status |
|---|---|---|---|---|
| TD-01 | Backend language and framework | Single-process API server; mature JSON schema tooling; good library support for text extraction | Python 3.10+ with FastAPI | PROPOSED |
| TD-02 | Database | Transactional storage of provenance plus a vector index in one instance | PostgreSQL 14+ with pgvector | PROPOSED |
| TD-03 | Embedding model | Runs locally; records identifier and version; no per-call cost | Sentence-transformer family model | PROPOSED |
| TD-04 | Lexical retrieval | Exact matching for identifiers, names, dates and numbers | PostgreSQL full-text search | PROPOSED |
| TD-05 | Model access | Provider-independent routing; configurable model identifier | OpenRouter API | SPECIFIED |
| TD-06 | Frontend | Supports evidence inspection in one action | React or equivalent | PROPOSED |
| TD-07 | Text extraction | PDF and DOCX to plain text with paragraph structure | Standard parsing libraries per format | PROPOSED |
| TD-08 | Schema validation | Inter-component contracts validated at both ends | A JSON schema validator | PROPOSED |
| TD-09 | Migrations | Versioned, repeatable, applied without manual edits | A migration tool | PROPOSED |
| TD-10 | Testing | Unit, integration, contract and end-to-end levels | pytest plus a frontend test framework | PROPOSED |
| TD-11 | Language model | Not selected in advance; chosen after feasibility checks | Deferred to Phase 0 | DEFERRED |
| TD-12 | Chunk size and overlap | Configurable, not constant | Values fixed by measurement on the corpus | DEFERRED |
| TD-13 | Relevance floor | Configurable, not constant | Fixed by measurement | DEFERRED |
| TD-14 | Passage limit | Bounded | Fixed by measurement | DEFERRED |
| TD-15 | Deployment | Single process, single database | Local machine | PROPOSED |

### 8.2 Why these are deferred rather than decided

- **TD-11, language model.** The evaluation is a comparison against a baseline using the *same* model. Choosing the model before building both makes the comparison impossible to set up fairly and would allow the choice to be justified by whatever happened to work.
- **TD-12 to TD-14.** Chunk size, relevance floor and passage limit interact with both the embedding model and the corpus. Setting them by intuition would fix an arbitrary number and then rationalise it afterwards. They are fixed by measurement during Phase 5 and recorded with the values used.
- **TD-15.** Distribution across services would add operational complexity with no requirement in Section 2 to justify it, and would risk turning an evaluation of provenance design into an evaluation of deployment plumbing.

### 8.3 OpenRouter's role, stated precisely

OpenRouter is an API routing and model-access layer. It is **not** a model. Inference is performed by the underlying providers; OpenRouter standardises request and response formats and routes each request to the provider serving the selected model.

What this means concretely for the build:

- Changing the configured model identifier changes which provider serves a request, with no change to application code (FR-065).
- The system therefore does not depend on any single provider, which is what makes the required model comparison feasible within the project's time budget.
- The adapter is the only code path that talks to a model. Everything else — ingestion, retrieval, provenance, revision handling — is deterministic and testable without any model call.
- Model behaviour is not stable over time, so the exact model identifier used for every recorded run is retained with that run.

---

## 9. Testing Strategy

**Status: SPECIFIED** (levels and purpose).

### 9.1 Levels

| Level | What it covers | Examples | Runs |
|---|---|---|---|
| Unit | Deterministic logic with no I/O | Chunk boundary placement; offset arithmetic; provenance record construction; revision status transitions; conflict rules; schema validators | Every commit |
| Integration | Real database, real ingestion path | Submit a document, chunk it, store provenance, retrieve it, resolve the returned reference back to the exact offsets and version | Every commit or nightly |
| Contract | The interfaces in Section 6 | Each component accepts and produces the specified schema; malformed and fabricated responses are rejected | Every commit |
| End-to-end | Full workflows through the interface | W1 to W5, including the cases where correct behaviour is to report a conflict or decline to answer | Before each increment closes |
| Fault injection | Failure paths in Section 7.6 | Provider timeout; rate limit; malformed model output; forged workspace identifier; empty extractable text | Before each increment closes |

### 9.2 Test data

The test corpus is a documented collection of documents that is synthetic, public, or supplied with permission. It contains, deliberately:

- material that is directly answerable from one passage;
- material whose answer requires combining several passages;
- at least one fact revised by a later document;
- at least one pair of documents making incompatible claims;
- topics the corpus does not cover at all.

No third-party personal data is used (NFR-009).

### 9.3 What testing must establish before evaluation begins

| Check | Requirement |
|---|---|
| Every evidence reference resolves to an existing chunk at accurate offsets, in a stated version | SC-2 |
| A fabricated evidence reference is rejected | FR-034 |
| An answer claim with no reference is marked unverified or dropped | FR-033 |
| A superseded passage is excluded from ordinary retrieval and reachable by inspection | FR-023, FR-024 |
| A correction creates a version and never overwrites | FR-051, FR-053 |
| A conflicting pair produces a reported conflict, not a selection | FR-044 |
| A question outside the corpus produces insufficient evidence | FR-028 |
| No secret appears in code, logs or client payloads | NFR-004 |
| Identical inputs produce identical retrieval and provenance | NFR-007 |

Evaluation does not begin until these checks pass. Evaluating a system whose provenance is not yet reliable would measure the wrong thing.

---

## 10. Evaluation Plan

**Status: SPECIFIED**

### 10.1 Design

MNEMOS is compared with a conventional retrieval-augmented baseline. The baseline uses the **same** corpus, embedding model, passage count, language model and generation settings, omitting only:

1. provenance-aware revision handling (supersession, exclusion of superseded material, conflict reporting);
2. the verification step.

Holding everything else constant is necessary. Otherwise any observed difference could be attributed to the model or the retriever rather than to the design under test. Both systems run on the same machine, and every run is logged with its configuration.

### 10.2 Scenarios and measures

| Scenario | Description | Primary measure | Correct outcome |
|---|---|---|---|
| Direct factual | Answer stated in one passage | Answer correctness; claim support | Correct answer with the passage cited |
| Multi-passage | Answer requires combining passages | Correctness; evidence completeness | Correct answer citing all required passages |
| Revised information | Later document revises a fact | Update handling | Current value returned; earlier value marked superseded |
| Conflicting sources | Two documents make incompatible claims | Conflict handling | Conflict reported with both sources |
| Insufficient evidence | Topic absent from the corpus | Insufficient-evidence behaviour | Evidence stated lacking; no invented answer |

### 10.3 Scoring

| Dimension | Method | Notes |
|---|---|---|
| Answer correctness | Judged against the expected answer by a documented rubric | Rubric calibrated on a sample scored twice, to check consistency |
| Evidence attribution | Whether each cited passage genuinely supports its claim | Assessed separately from whether a citation is present |
| Update handling | Whether the current value is returned and the earlier marked superseded | Revised-information scenario only |
| Conflict handling | Whether both sources are reported | Conflicting-sources scenario only |
| Insufficient-evidence behaviour | Whether a refusal is produced with the reason | Insufficient-evidence scenario only |
| Automated reference-free metrics | Computed as a secondary measure | Depends on a model acting as judge; treated as indicative only |
| Latency | Wall-clock time per request | Both systems, same machine |
| Model usage | Model calls and tokens consumed per request | Both systems |

Reporting is per question and per scenario, not only as an aggregate. A system can score well overall while failing exactly the scenarios that motivated the design, and an aggregate would conceal that.

### 10.4 What the evaluation must report honestly

- Results as observed, including failures.
- The additional cost of verification and provenance handling, which offsets their benefit. The trade-off is reported, not assumed favourable.
- The test-set size, rubric and acceptance criteria, which are finalised and reviewed with the supervisor before evaluation begins.

No performance figure, accuracy percentage or user evaluation appears in this blueprint, because no implementation or measurement has yet taken place.

---

## 11. Phased Roadmap

**Status: SPECIFIED** (phases and gates). Durations are indicative and depend on supervisor scheduling.

Each phase ends with a gate. An increment is not complete until its acceptance tests pass; a phase does not begin until the previous gate is cleared.

| Phase | Focus | Principal deliverable | Gate |
|---|---|---|---|
| 0 | Foundations | Repository, environment, dependency manifest, migration tooling, feasibility checks for TD-11 to TD-14 | Clean checkout builds; migrations apply; model candidates shortlisted |
| 1 | Application and ingestion | Backend skeleton, access control, schema, extraction, chunking, provenance capture, indexing | Every ingested document has complete provenance records; FR-010 to FR-019 pass |
| 2 | Retrieval and evidence | Semantic plus lexical retrieval, evidence references, superseded exclusion, bounded passages | Every returned passage traces to an exact source location and version; FR-020 to FR-028 pass |
| 3 | Agents and orchestration | Orchestrator, memory management, verification, adapter, schema contracts, trace logging | Contract tests pass; every step of every request is traceable; FR-030 to FR-067 pass |
| 4 | Revision and interface | Supersession, conflict detection, corrections, complete user workflows | Revision and conflict scenarios pass end to end; W1 to W5 demonstrated; FR-070 to FR-076 pass |
| 5 | Evaluation and deployment | Evaluation corpus, baseline, scoring, measurement, packaged application, documentation | Results reproducible from the documentation; SC-1 to SC-6 measured and reported |
| 6 | Consolidation | Defect fixes, simplification where a component added cost without benefit, final documentation | No open must-have requirement; simplification decisions recorded |
| 7 | Write-up and review | Results chapter, discussion, conclusion, supervisor review | Submission package complete |
| 8 | Final verification | Re-run evaluation from a clean checkout against the documentation | Independent reproduction succeeds |

### 11.1 Scheduling note on Phase 5

Phase 5 is the most likely to overrun, because evaluation depends on a working system and a complete corpus. Two mitigations are built into the plan: the corpus is assembled during Phase 2 rather than Phase 5, and the baseline is built in Phase 3 alongside the verification step, so that both systems exist together and can be run under identical conditions.

---

## 12. Engineering Standards

| Area | Standard |
|---|---|
| Source control | Git, with one branch per increment; commits describe the requirement addressed |
| Configuration | Environment variables, with an example file containing placeholders and no real secrets |
| Secrets | Never committed, never logged, never sent to the browser (FR-064, NFR-004) |
| Schema discipline | Every inter-component payload validated; a validation failure is an error (FR-061) |
| Logging | Structured logs; request traces include step, model id, settings and usage; document text minimised (NFR-010) |
| Error handling | Typed failures; every failure path returns a stated outcome (FR-067, NFR-006) |
| Database access | Parameterised queries only; no string-built SQL |
| Migrations | Versioned, applied from scripts, never by manual edit |
| Tests | A requirement is not complete until the test that verifies it exists and passes |
| Documentation | README covering installation, configuration and running the evaluation; each phase updates it |

### 12.1 Security and privacy posture

Stated plainly, because these claims are frequently overstated:

| Measure | Implementation | Not claimed |
|---|---|---|
| Access control | Workspace and document level, enforced server-side | Enterprise-grade identity, SSO or audit certification |
| Transport to provider | HTTPS to OpenRouter | End-to-end encryption beyond TLS |
| Secrets | Server-side environment variables | Hardware-backed secret storage |
| Personal data | Test corpus synthetic, public or permissioned | Handling of regulated personal data |
| Content leaving the system | Only the passages a request requires; disclosed plainly to the user | Local-only inference |

The external dependency is disclosed: when a model is called, the passages required for that request leave the local system. This is a property of the design, not a defect to be hidden.

---

## 13. Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | Evaluation corpus too small to support any conclusion | Medium | High | Assemble the corpus from Phase 2; fix size with the supervisor before Phase 5 |
| R-02 | Verification adds cost and latency without measurable benefit | Medium | Medium | Measure and report the trade-off honestly; the finding is a valid result |
| R-03 | Model behaviour changes between runs, invalidating comparison | Medium | High | Record the exact model identifier and settings per run; run both systems in the same session |
| R-04 | Model output does not conform to the claim schema | Medium | Medium | Schema validation with bounded retry; malformed output rejected and reported (FR-061) |
| R-05 | Automated conflict detection produces false positives | High | Medium | Conservative detection; report candidates rather than resolving them (FR-044, FR-055) |
| R-06 | Offset computation drifts from the displayed text | Medium | High | Offset reconstruction test on every format; references resolve or are rejected (SC-2) |
| R-07 | Phase 5 overruns the available time | Medium | High | Corpus prepared early; baseline built in Phase 3; scope reduction recorded rather than concealed |
| R-08 | Hosted provider outage during evaluation | Low | Medium | Typed error handling; runs repeated and the interruption recorded |
| R-09 | Decomposition proves not to justify its cost | Medium | Low | This is an anticipated outcome; the evaluation is designed to detect it and report it |
| R-10 | Scope creep toward additional agents or web browsing | Medium | High | Binding constraint 0.3.1; any change requires a documented scope change |

---

## 14. Definition of Done

An increment is done when all of the following hold. This is the checklist used at each phase gate.

| # | Condition |
|---|---|
| 1 | Every requirement it addresses has a passing test that names the requirement identifier |
| 2 | Every inter-component payload is validated, and a malformed payload is proven to be rejected |
| 3 | Every failure path in Section 7.6 relevant to the increment returns a stated outcome |
| 4 | Every model call is logged with model identifier, settings and usage |
| 5 | No secret appears in code, logs or client payloads |
| 6 | The trace for a request can reconstruct that request |
| 7 | Documentation is updated to match the increment |
| 8 | Any decision that departs from this blueprint is recorded, with its reason |

### 14.1 Traceability

Each functional requirement in Section 2 maps to an objective in Chapter One, to a phase in Section 11, and to at least one test. A requirement with no test is not implemented; a test with no requirement is either documentation or dead code and is removed.

### 14.2 Consistency with Chapter Three

This blueprint and Chapter Three describe the same system. Where they could be read as diverging, the following hold:

| Topic | Chapter Three | This blueprint |
|---|---|---|
| Components | Orchestrator plus Retrieval, Memory Management, Verification | Identical; no additional components |
| OpenRouter | Routing and model-access layer, not a model | Identical, restated in Section 8.3 |
| Revision conditions | Current, old, superseded, unresolved conflict | Identical; status enum in Section 5.2 |
| Evidence reference | Workspace, source, version, chunk, offsets, page, timestamp, revision status | Identical; JSON form in Section 5.3 |
| Baseline | Conventional RAG, same corpus, model and settings, omitting revision handling and verification | Identical; Section 10.1 |
| Evaluation scenarios | Five scenarios | Identical; Section 10.2 |
| Technology choices | Not committed before feasibility checks | Named as candidates and labelled PROPOSED; model left DEFERRED |
| Multi-agent decomposition | A hypothesis to be tested | Identical; R-09 anticipates a negative result |
| Results | None reported | None reported |

Any future divergence is a defect in one of the two documents and must be resolved rather than tolerated.

---

## Appendix A — Requirement to phase map

| Phase | Requirements addressed |
|---|---|
| 1 | FR-001 to FR-019 |
| 2 | FR-020 to FR-028 |
| 3 | FR-030 to FR-035, FR-040 to FR-044, FR-060 to FR-067 |
| 4 | FR-050 to FR-056, FR-070 to FR-076 |
| 5 | SC-1 to SC-6, NFR-001 to NFR-012 |

## Appendix B — Glossary

| Term | Meaning |
|---|---|
| Evidence reference | A stable identifier pointing to a chunk at exact offsets in a specific document version |
| Provenance | The recorded origin of a passage: which document, which version, where in it, captured when |
| Claim-level attribution | Requiring each individual claim, not the answer as a whole, to carry evidence |
| Superseded | A statement replaced by a later version of the same fact, retained but excluded from ordinary retrieval |
| Unresolved conflict | Two sources making incompatible claims, neither shown to supersede the other |
| Insufficient evidence | The stated outcome when the corpus does not answer the question |
| Baseline | A conventional retrieval-augmented pipeline used for comparison, lacking revision handling and verification |
| Adapter | The single code path through which all model calls pass |

---

*End of blueprint.*

# AGENT_ARCHITECTURE.md — MNEMOS Agent Contracts (v1)

Exactly four components (blueprint §0.3.1). Agents are logical modules in one
process — not network services. Control flow is deterministic application
code; models never choose the control path. All contracts are versioned;
this document is contract version **v1** (Phases 3–4).

## Responsibility matrix

| Agent | Responsibility | Model calls | Tools (controlled services only) | Writes |
|---|---|---|---|---|
| Orchestrator | validate → retrieve → generate → verify → status → persist | 0 direct | RetrievalService, GenerationService, VerificationService, ConversationService | traces, conversations |
| Retrieval Specialist | hybrid search, scope/status filters, evidence refs | 0 (embedding only) | RetrievalService (RPC match_chunks/lexical_chunks) | none |
| Memory Management Specialist | corrections, status transitions, history, conflicts | 0 | MemoryService, KnowledgeRepository | versions, chunks, links, conflicts (via service) |
| Evidence Verification Specialist | per-claim support judgement, conflict candidates | 1 per answer | VerificationService (DB-resolved evidence) | none (judgements returned) |

Generation is a service invoked by the orchestrator (1 model call per answer).
No agent executes SQL, shell or filesystem operations. No agent-to-agent free
conversation exists.

## Contracts

### Orchestrator (`agents/orchestrator.py`)
- **Input**: `user_id` (verified JWT), `workspace_id`, `question`, optional
  `conversation_id`, `mode` (orchestrated|direct), `agent_id`, `baseline`.
- **Output**: `OrchestrationResult{answer: GroundedAnswer, interaction_id, retrieval}`.
- **Failure behaviour**: typed error statuses (`error`, `unverified`); never a
  fabricated partial answer; every step recorded even on failure.
- **Logging**: interaction + step rows (component, operation, status,
  inputs_ref/outputs_ref as ids, model_id, usage, duration). No chain-of-thought.

### Retrieval (`services/retrieval_service.py`)
- **Input**: `RetrievalRequest{workspace_id, query, limit≤20, filters}`.
- **Output**: `RetrievalResponse{results[RetrievedPassage], searched, empty_reason}`.
- **Rules**: superseded excluded unless `include_superseded`; model-scoped
  vectors; RRF(k=60) fusion; relevance floor; reject over-limit (no clamping).
- **Failure**: explicit empty result with reason; foreign workspace → NotFound.

### Generation (`services/generation_service.py`)
- **Input**: question + `list[RetrievedPassage]`.
- **Output**: `GeneratedAnswer{claims[GeneratedClaim], declined, decline_reason}`
  validated against `GENERATION_SCHEMA`; evidence ids enforced against the
  supplied set (fabricated ids stripped; empty-id claims kept for unverified
  marking). Baseline path: plain text, no schema, no verification.
- **Failure**: `InvalidModelOutput` on schema violation; abstention when
  evidence insufficient; no model call on empty retrieval.

### Verification (`services/verification_service.py`)
- **Input**: `list[GeneratedClaim]` + workspace scope. Evidence text is
  resolved from the DB by id — never accepted from the model.
- **Output**: `list[VerifiedClaim]` (verdict ∈ supported, partially_supported,
  unsupported, contradicted, insufficient_evidence, verification_failed),
  `list[CandidateConflict]`, `verification_failed` flag.
- **Rules**: unresolvable/foreign ids rejected before the model call; missing
  judgement ⇒ verification_failed; failure never means support; conflicts
  reported with both sides, never auto-resolved.

### Memory (`services/memory_service.py`)
- **Input**: `CorrectionRequest{chunk_id, corrected_text, reason}`;
  status changes; `ConflictResolution{conflict_id, decision, note}`.
- **Output**: `CorrectionResult{old_chunk_id, new_chunk_id, new_version_id,
  relation, status}`; history chains.
- **Rules**: owner-only; new version + chunk created, old preserved and linked
  (`corrects`, origin `user_correction`); restricted status transitions
  (superseded terminal; supersession requires successor via correction);
  conflict resolution is a user decision only.

## Direct specialist conversations

`POST /api/v1/workspaces/{id}/ask` with `mode=direct` + `agent_id` records the
conversation as direct with that specialist (DB CHECK enforces consistency).
The same authorization, provenance, verification and logging infrastructure
applies; a direct conversation cannot bypass controlled services. Currently
direct mode routes through the same deterministic pipeline scoped to the
selected specialist's responsibility; specialist-specific dialogue policies
are a documented future refinement, not a hidden capability.

## Observability

Every request produces an `interaction` row and ordered `step` rows:
execution id, component, operation, status, model id, settings, usage,
duration, error code. Inputs/outputs are stored as references (ids, counts),
not raw document text (NFR-010). Traces are owner-private (RLS).

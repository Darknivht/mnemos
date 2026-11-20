# DATABASE_SCHEMA.md — MNEMOS Database Schema

Platform: Supabase managed PostgreSQL 17 + pgvector (ADR-001, ADR-010).
All schema lives in version-controlled migrations (`supabase/migrations/`).
**Status: migrations written and reviewed; not yet applied to any database**
(no remote credentials, no Docker on the development machine — see TRACKER.md).

## Migrations

| File | Content |
|---|---|
| `20261119223427_foundational_schema.sql` | profile, workspace, workspace_member, user_preference; triggers; RLS; grants |
| `20261119223429_storage_documents_bucket.sql` | private `documents` bucket + owner-scoped object policies |
| `20261119235412_knowledge_schema.sql` | knowledge entities, traces, conversations, retrieval functions, pgvector |

## Entity relationship overview

```mermaid
erDiagram
    auth_users ||--|| profile : "has"
    auth_users ||--o{ workspace : "owns"
    workspace ||--o{ workspace_member : "has"
    workspace ||--o{ source : "contains"
    source ||--o{ document_version : "versions"
    document_version ||--o{ chunk : "segments"
    chunk ||--|| embedding : "vector"
    chunk ||--o{ revision_link : "from"
    chunk ||--o{ revision_link : "to"
    chunk |o--o| chunk : "superseded_by"
    document_version |o--o| document_version : "superseded_by"
    workspace ||--o{ conflict : "reports"
    workspace ||--o{ conversation : "has"
    conversation ||--o{ message : "contains"
    workspace ||--o{ interaction : "traces"
    interaction ||--o{ step : "steps"
    conversation |o--o{ interaction : "context"
```

## Ownership model

- Every knowledge row resolves to a workspace; workspace membership
  (`is_workspace_member`) gates reads; **owner-only** gates writes on
  source/version/chunk/embedding (RLS `WITH CHECK` joins to `source.owner_id`).
- Conversations and messages are private to their owner (stricter than
  workspace membership).
- Traces (interaction/step) are private to the workspace owner.
- Anonymous role has **no grants** on any table.

## Key constraints (requirement-carrying)

| Constraint | Requirement |
|---|---|
| `unique (workspace_id, content_hash)` on source | idempotent ingestion (2B) |
| `unique (source_id, version_number)` | monotonic versions (FR-019) |
| `unique (document_version_id, ordinal)` and `(start_offset, end_offset)` | no duplicate chunks (FR-016) |
| `CHECK end_offset > start_offset >= 0` | offset validity (SC-2) |
| `CHECK revision_status <> 'superseded' OR superseded_by_chunk IS NOT NULL` | FR-051 |
| No DELETE policies on document_version/chunk | FR-053 (history survives) |
| `embedding.dimensions = 384` CHECK + model_id column | FR-017/018 (no mixed vectors) |
| `conversation_mode_agent` CHECK | direct mode must name a specialist (4B) |
| `unique (conversation_id, ordinal)` on message | ordered history |
| `unique (interaction_id, ordinal)` on step | ordered trace |

## Indexes

- `source(workspace_id, submitted_at desc)`, `source(workspace_id, processing_status)`
- `chunk.fts` GIN (stored generated tsvector, english) — lexical retrieval
- `embedding.vector` HNSW `vector_cosine_ops` — semantic retrieval (cosine)
- `embedding(model_id)` — model-scoped search (FR-018)
- conversation/message/interaction/step ordered-access indexes

## Retrieval functions (SECURITY INVOKER — RLS applies)

- `match_chunks(query_embedding, ws_id, match_count, include_superseded, embedding_model)`
  — cosine distance (`<=>`), workspace-scoped, superseded excluded by default,
  model-scoped, hard limit 50.
- `lexical_chunks(query_text, ws_id, match_count, include_superseded)`
  — `websearch_to_tsquery` + `ts_rank`, same scoping.

## Deletion behaviour

- Source deletion (owner-only) cascades to versions → chunks → embeddings;
  the service removes the storage object afterwards (documented retention:
  a failed storage delete is logged for cleanup, never silently orphaned).
- Corrections never delete: new version/chunk + supersession links (Phase 4A).

## Status fields

- `source.processing_status`: pending → extracting → extracted → chunking →
  indexing → ready | failed (smallest practical machine; failures sanitized).
- `chunk.revision_status`: current | old | superseded | disputed.
- `conflict.status`: unresolved | user_review_required | resolved | dismissed.
- `message.answer_status`: supported | partly_supported | unsupported |
  unverified | insufficient_evidence | conflict | error.

# ADR-010 — Knowledge schema on Supabase with pgvector

- **Date:** 2026-11-20
- **Status:** Accepted (Phase 2A); deployment verification pending credentials

## Context

Phase 2 requires the blueprint §5 knowledge model (source → version → chunk →
embedding, revision links, traces) plus conversations for Phases 3–4. ADR-001
fixed Supabase; ADR-006 gated pgvector availability.

## Decision

One migration (`20261119235412_knowledge_schema.sql`) creates the full
knowledge/trace/conversation schema with:
- enums for all status fields (smallest practical state machines);
- requirement-carrying constraints (offset validity, supersession⇒successor,
  idempotent content hash, ordered messages/steps, mode/agent consistency);
- membership-based RLS reads, owner-only writes, **no DELETE policies** on
  version/chunk (FR-053); conversations/traces private to owner;
- stored generated `tsvector` + GIN for lexical search; HNSW cosine index for
  vectors; `SECURITY INVOKER` SQL retrieval functions so RLS applies even to
  function calls;
- `vector(384)` fixed to the verified local embedding model (ADR-011).

Schema is created now (not per-phase) because Phases 3–4 contracts reference
these tables; creating them later would force contract churn. No speculative
tables beyond the blueprint + milestone directive entities.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Split migrations per subphase | Cross-phase FKs (message→conversation, step→interaction) would need rework; one reviewed migration is simpler and still append-only |
| JSONB-only knowledge store | Violates cross-phase rule 1: explicit relationships need relational integrity |
| SECURITY DEFINER retrieval functions | Would bypass RLS; invoker + grants keeps one authorization model |
| Separate trace database | Second datastore forbidden without justification |

## Consequences

- pgvector extension creation is part of the migration; the ADR-006 gate
  becomes "does `supabase db push`/`db reset` succeed" — still unverified
  without credentials/Docker (reported honestly).
- 384-dimension CHECK means an embedding-model change requires a new
  migration + explicit reindex (never silent mixing).

## Verification

Migration SQL reviewed; constraint/RLS logic unit-tested via fakes; real
execution pending infrastructure (TRACKER.md).

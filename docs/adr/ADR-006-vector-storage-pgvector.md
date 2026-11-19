# ADR-006 — Vector storage: pgvector on Supabase, local embeddings, availability gate

- **Date:** 2026-11-19
- **Status:** Accepted (with a Phase 1 verification gate)

## Context

FR-017/018 require embeddings stored with model id/version and never mixed across models;
FR-020 requires hybrid semantic+lexical retrieval; the blueprint requires provenance and
vectors in one transactional database. ADR-001 moved the platform to Supabase. pgvector
availability on the specific project/tier must be validated, per the directive ("subject to
extension availability and validation").

## Decision

1. **pgvector** (`vector` extension) on Supabase PostgreSQL is the vector store. Vectors live
   in the `embedding` table alongside provenance (blueprint §5.2), enabling transactional
   ingest/correction and workspace/status-filtered similarity search.
2. **Lexical signal**: PostgreSQL full-text search (TD-04) in the same database; hybrid
   ranking combines both signals (FR-020/021).
3. **Embeddings generated locally** (TD-03, PROPOSED): a sentence-transformer-family model
   running on CPU (NFR-002). Exact model chosen in Phase 1 feasibility; id, version and
   dimensions recorded per vector (FR-017). Dimension is fixed by the chosen model and
   declared in the migration.
4. **Model-change discipline** (FR-018): chunks whose embedding model differs from the
   configured one are marked for reindex and excluded from similarity search until reindexed.
5. **Verification gate (Phase 1, before any schema migration):**
   - `CREATE EXTENSION vector` succeeds on the project (SQL editor or migration dry-run on
     local CLI stack first);
   - chosen index type (HNSW vs IVFFlat) validated against expected corpus size and tier
     memory;
   - dimensions supported by the installed pgvector version.
6. **Fallback if the gate fails** (recorded, not silent): re-run gate on a different
   Supabase tier/region; if still unavailable, propose exact-match + FTS-only retrieval as a
   documented scope reduction, or a separate vector store **only** via a new ADR with
   justification (directive §5 forbids an undocumented second database).

## Alternatives considered

| Alternative | Why not |
|---|---|
| Dedicated vector DB (Qdrant/Chroma/Pinecone) | Breaks one-DB transactionality for provenance+vector writes; second datastore needs documented justification; operational overhead |
| Supabase Vector Buckets (S3-backed) | Designed for large-scale durable vector storage; overkill for a personal corpus and separates vectors from relational provenance |
| OpenRouter/hosted embedding APIs | Per-call cost, network dependency, silent model drift risk; local embeddings are reproducible (NFR-007) |
| SQLite-vec / FAISS in-process file | No RLS, no transactional join with provenance, extra persistence path outside the database |

## Consequences

- One database, one migration path, RLS covers vectors too.
- Hybrid retrieval is plain SQL — testable deterministically (NFR-007).
- Risks: free-tier memory limits for HNSW builds; extension availability per tier/region;
  local embedding speed on CPU (measure in Phase 1). All are gate items, not assumptions.
- Index parameters are deferred to measurement (with TD-12..14), not guessed now.

**Replaceability:** vectors are standard pgvector columns; exportable to any pgvector host.

## Verification

Phase 0: decision + gate documented; no extension created, no tables created. Gate executes
in Phase 1 with real credentials and is recorded in TRACKER.md.

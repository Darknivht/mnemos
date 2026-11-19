# ADR-001 — Supabase as the managed database platform

- **Date:** 2026-11-19
- **Status:** Accepted
- **Deciders:** Project owner (directive), engineering foundation (Phase 0)

## Context

The blueprint (TD-02, TD-15) proposes a self-managed PostgreSQL 14+ instance with pgvector,
chosen so provenance records and vectors live transactionally in one database. The project
owner has directed a change of infrastructure: use **Supabase** instead of independently
provisioning and maintaining PostgreSQL. MNEMOS also needs authentication, file storage for
original documents, and row-level access boundaries (FR-001..004, FR-010, NFR-005) — all of
which would otherwise be built by hand.

## Decision

Use Supabase as the single backend data platform:

1. **Supabase PostgreSQL** (managed; major version 17, matched locally via CLI) — the only
   database. All blueprint §5 information content is preserved unchanged.
2. **Supabase Auth** as identity provider (Phase 1).
3. **Supabase Storage** for original user documents — private, user-scoped buckets (Phase 1).
4. **Row Level Security** on every user-owned table, deny by default.
5. **Versioned migrations** via Supabase CLI in `supabase/migrations/`.
6. **pgvector** extension for embeddings, subject to the availability gate in ADR-006.
7. Official client libraries: `supabase-js` (browser, anon key + RLS) and controlled
   server-side access from repositories.

No second database is introduced. No production schema is created in Phase 0.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Self-managed PostgreSQL (blueprint proposal) | Owner directive supersedes; adds provisioning, backup, auth and storage work with no research benefit |
| Separate vector DB (Qdrant/Chroma/Pinecone) | Splits provenance and vectors across stores, breaking transactional guarantees (FR-053, blueprint §5); extra operational cost |
| SQLite + local vector index | No managed Auth/Storage/RLS; weaker concurrency; diverges more from blueprint |
| Firebase/other BaaS | No relational provenance model or SQL/pgvector; poor fit for revision chains and joins |

## Consequences

**Positive:** managed backups/availability; Auth + Storage + RLS reduce custom security code;
CLI gives local dev parity and versioned migrations; pgvector keeps one-DB transactionality.

**Negative / risks:**
- Divergence from blueprint text — recorded here; the final report must state the actual
  platform (blueprint §14.2). Academic objectives are unaffected.
- Network dependency: DB latency now includes internet round-trip; NFR-001 measurements must
  separate provider latency.
- Free-tier limits (DB size, Storage, project pausing after inactivity) — verify in Phase 1.
- Platform lock-in is moderate: schema is plain PostgreSQL + pgvector, so exit to any
  PostgreSQL host is possible; Auth/Storage integrations would need replacement.

**Replaceability:** high for the database (standard SQL migrations), moderate for Auth/Storage.

## Verification

Phase 0: CLI project initialized (`supabase/config.toml`), migration conventions documented,
RLS/storage strategy in `docs/SUPABASE.md`. Connectivity and extension availability are
Phase 1 gates requiring real project credentials from the owner.

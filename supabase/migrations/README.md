# Supabase migrations

This directory holds **version-controlled SQL migrations** — the single source of
truth for the MNEMOS database schema. It is intentionally empty in Phase 0:
no production tables are created before the schema is designed and reviewed
(Phase 1).

## Rules

1. Create migrations only via the CLI:
   ```bash
   supabase migration new <snake_case_description>
   ```
   This produces `<UTC timestamp>_<description>.sql`. Never hand-name files.
2. Migrations are **append-only**. Never edit a migration that has been applied
   to a shared/remote database; write a new corrective migration instead.
3. Every migration must be reviewed against `docs/SUPABASE.md` (RLS checklist)
   before it is applied anywhere beyond a local throwaway database.
4. Destructive changes (`DROP`, `DELETE`, type narrowing) require an explicit
   documented justification and a backup/rollback note in the PR description.
5. Apply locally with `supabase db reset` (rebuilds local DB from migrations +
   seed). Apply to the linked remote project with `supabase db push` — only
   after review, and never during Phase 0.
6. Dashboard-only schema edits are prohibited: if a change is made in the
   dashboard during exploration, capture it with `supabase db diff` into a
   migration before it is considered real.

## Planned first migrations (Phase 1, not yet written)

| Order | Content | Requirements |
|---|---|---|
| 1 | Extensions: `vector` (pgvector) — verify availability first | FR-017, TD-02 |
| 2 | Core provenance schema: workspace, source, document_version, chunk, embedding, revision links | FR-002, FR-016..019, FR-050..054 |
| 3 | Trace schema: interaction, step | FR-062, FR-063 |
| 4 | RLS policies for every user-owned table (deny by default) | FR-003, NFR-005 |
| 5 | Storage bucket + object policies for original documents | FR-010, FR-011 |

See `docs/SUPABASE.md` for the full strategy.

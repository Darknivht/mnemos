# BACKUP_AND_RECOVERY.md — MNEMOS (Phase 6C)

## What is backed up where
| Data | Location | Backup mechanism |
|---|---|---|
| Relational data (sources, versions, chunks, embeddings, traces, conversations) | Supabase PostgreSQL | Supabase managed backups (plan-dependent; verify your tier) + `pg_dump` for portability |
| Original documents | Supabase Storage (private `documents` bucket) | **NOT included in DB backups** — object storage must be backed up separately |
| Schema | `supabase/migrations/*.sql` in Git | Version-controlled; reproducible via `supabase db push` / `db reset` |
| Config/secrets | Environment (never in Git) | Operator-managed secret store |

**Critical:** a database backup does NOT include Storage objects. Back up both.

## Procedures
### Database backup (manual, portable)
```bash
# Requires the project's connection string (operator secret).
pg_dump "$SUPABASE_DB_URL" --no-owner --format=custom -f mnemos_db.dump
```
### Storage backup
Use Supabase Storage API / S3-compatible tooling to copy the `documents` bucket
to durable storage. Record object paths alongside the DB dump so references
remain resolvable.

### Restore
1. Provision a Supabase project; apply migrations (`supabase db push`).
2. Restore DB: `pg_restore --no-owner -d "$SUPABASE_DB_URL" mnemos_db.dump`.
3. Restore Storage objects to the `documents` bucket preserving paths.
4. Re-point backend/frontend env; verify `/ready`, sign-in, and a known source.

## Limitations (honest)
- Free-tier Supabase backup retention/point-in-time recovery is limited; verify
  the actual plan before relying on it.
- Embeddings can be regenerated from extracted text (local model) if vectors
  are lost but `document_version.extracted_text` survives — a documented
  recovery path, not an automatic one.
- Corrections/history are append-only; restoring an older dump intentionally
  rolls back knowledge state — record the restore point.
- No automated cross-region replication is configured in this prototype.

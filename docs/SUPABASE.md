# docs/SUPABASE.md — Supabase Integration Strategy

Platform decision: [ADR-001](adr/ADR-001-supabase-managed-database.md). Vector gate:
[ADR-006](adr/ADR-006-vector-storage-pgvector.md). **Phase 0 status: strategy + CLI
scaffolding only. No remote project linked, no schema created, no destructive operations.**

## 1. Connection strategy

| Context | Client | Credential | Enforcement |
|---|---|---|---|
| Browser | `@supabase/supabase-js` (factory in `frontend/src/lib/supabase.ts`) | anon/publishable key (`VITE_SUPABASE_ANON_KEY`) | RLS on every table; Auth JWT identifies the user |
| Backend (default) | controlled server-side access from `backend/src/mnemos/db/` repositories | anon key + forwarded user JWT where possible | RLS applies; ownership also checked in services |
| Backend (privileged, exceptional) | server-side only | `SUPABASE_SERVICE_KEY` | Bypasses RLS — used only for operations that genuinely require it (e.g. admin maintenance), never for user-request paths that RLS can serve |

Rules:
- The service key never appears in frontend code, `VITE_` variables, logs or responses.
- Repositories are the only SQL path; parameterized queries only; agents never see SQL.
- Server-side library choice (`supabase-py` vs direct Postgres driver/PostgREST) is a
  Phase 1 decision recorded as an ADR when the first repository is written; both respect
  the same boundaries.

## 2. CLI approach

- Supabase CLI ≥ 2.x (2.110 used in Phase 0). Project config: `supabase/config.toml`
  (PostgreSQL 17 local; auth site URL `http://localhost:5173`; storage limit 20 MiB).
- Local stack: `supabase start` (requires Docker Desktop). Ports: API 54321, DB 54322,
  Studio 54323. Local keys printed by `supabase status` are development-only values.
- Link remote: `supabase link --project-ref <ref>` (owner action, Phase 1).
- Migration workflow: `supabase migration new` → write SQL → `supabase db reset` (local
  rebuild) → review → `supabase db push` (remote, only after approval).
- Dashboard exploration is allowed, but any resulting change must be captured via
  `supabase db diff` into a migration before it counts.

## 3. Migration strategy (Phase 1 onward)

Conventions: `supabase/migrations/README.md`. Planned order:

1. Extensions (`vector`) — **after** the ADR-006 availability gate passes.
2. Core provenance schema (blueprint §5.2): `workspace`, `source`, `document_version`,
   `chunk`, `embedding`, revision links; constraints carrying FR-002/016/050–054
   (offset CHECKs, ordinal uniqueness, superseded⇒successor, no app delete path).
3. Trace schema: `interaction`, `step` (FR-062/063).
4. RLS policies for every table (same migration as the table — see §4).
5. Storage bucket + object policies (§5).

Safe evolution: additive-first (new columns nullable/defaulted, backfill, then constrain);
destructive changes require justification + approval + rollback note; applied migrations
are never edited.

Seed strategy: `supabase/seed.sql` is empty by policy in Phase 0. Later seeds must be
idempotent, synthetic/public (NFR-009), and reviewed. The evaluation corpus is loaded by a
documented script in Phase 2+, not by dashboard clicks.

## 4. Row Level Security plan

Principles:
- **Deny by default**: `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` in the creating
  migration; no policy ⇒ no access for anon/authenticated roles.
- Ownership chain: every user-owned row resolves to `workspace.owner_id = auth.uid()`.
  Child tables (source → version → chunk → embedding; interaction → step) check ownership
  through their parent, ideally via a `SECURITY DEFINER` helper function marked `STABLE`
  to keep policies simple and fast.
- Policies per operation (SELECT/INSERT/UPDATE/DELETE) rather than one `FOR ALL` blanket.
- `chunk`/`document_version`: **no DELETE policy** for application roles (FR-053);
  corrections are INSERT + UPDATE(status) only, inside transactions.
- Service-role bypasses RLS by design — therefore privileged code paths are minimal,
  server-side, and reviewed; user-request paths prefer RLS-enforced access.
- Every policy ships with a negative test (forged workspace id returns nothing, FR-003).

RLS review checklist (per migration):
- [ ] RLS enabled on every new user-owned table
- [ ] Ownership predicate present for each allowed operation
- [ ] No `USING (true)` on user-owned data
- [ ] No DELETE policy where history must survive
- [ ] Negative cross-workspace test written
- [ ] Grants reviewed (new tables are not auto-exposed by default on current Supabase)

## 5. Storage plan (original documents)

- **Private bucket** `documents` (no public reads). Created via migration/SQL, not dashboard.
- **User-scoped paths**: `<user_id>/<workspace_id>/<source_id>/<version>/<filename>` —
  first folder segment is the owner, enabling simple object policies:
  `(storage.foldername(name))[1] = auth.uid()::text` plus workspace-membership check.
- **Limits**: 20 MiB per file (config.toml; revisit with measurement, FR-011); allowed MIME
  types restricted to PDF/DOCX/plain text at bucket level AND validated server-side
  (content sniffing, not just declared type).
- **Access**: signed URLs with short expiry for download/preview; no permanent public URLs.
- **Lifecycle**: original file is the archival artifact; extracted text/chunks live in
  Postgres. Deleting a source (future, owner-initiated) must handle both stores in one
  documented procedure; versions are never silently dropped (FR-053 applies to records;
  file retention policy is a Phase 1 decision).
- **Responsibilities**: Storage = bytes of the original; Postgres = extracted text,
  provenance, embeddings, traces. Neither duplicates the other's job.

## 6. Authentication plan (Phase 1)

- Supabase Auth email/password initially (simplest defensible flow); JWT verified
  server-side by the backend on every request.
- `workspace.owner_id` references `auth.users.id`.
- Frontend never trusts its own session checks for authorization — the server and RLS decide.
- Password policy: ≥8 chars, letters+digits (config.toml). Email confirmation enabled on
  the remote project (local default differs; recorded).

## 7. Required environment variables

See [ENVIRONMENT.md](ENVIRONMENT.md). Summary: `SUPABASE_URL`, `SUPABASE_ANON_KEY`,
`SUPABASE_SERVICE_KEY` (server), `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (browser).

## 8. Owner manual steps (before remote verification)

1. Create a Supabase project (region close to Nigeria/Europe for latency; record choice).
2. Copy URL + anon key into `.env` and `frontend/.env.local`; service key and JWT secret
   into `.env` only.
3. Install Docker Desktop if local-stack development is wanted.
4. `supabase link --project-ref <ref>` (after review of this document).
5. Verify pgvector availability (ADR-006 gate) — recorded in TRACKER.md.

## 8a. Phase 1B implementation status (2026-11-19)

**Implemented (code + migrations, verified offline):**
- Migrations: `20261119223427_foundational_schema.sql` (profile, workspace,
  workspace_member, user_preference; triggers; RLS deny-by-default; explicit
  grants) and `20261119223429_storage_documents_bucket.sql` (private `documents`
  bucket, owner-scoped path policies, 20 MiB, PDF/DOCX/TXT/MD only).
  Both non-destructive; rollback notes included; **not applied to any remote**.
- Backend: `integrations/supabase/` (JWT verification HS256+JWKS, user-scoped and
  privileged client factories), repository interfaces + Supabase implementations,
  `WorkspaceService` (ownership enforcement), `/api/v1/me` + `/api/v1/workspaces`
  CRUD, all protected by verified Bearer tokens (ADR-009).
- Frontend: `AuthProvider` (real supabase-js sessions), sign-in/sign-up page,
  `UserMenu` (identity/settings/sign-out), `WorkspaceApi` typed client.
- Tests: 20 new unit/API tests passing; **11 integration tests written** covering
  the required isolation scenarios (owner access, cross-user denial, anonymous
  denial, forged-owner rejection, membership guards, storage privacy).

**NOT verified (infrastructure unavailable on this machine):**
- Remote connectivity: no Supabase project credentials provided.
- Local stack: Docker is not installed, so `supabase start` cannot run.
- Therefore migrations have not been executed anywhere yet, and the integration
  suite SKIPS with stated reasons (never fake-passes).

**To run the integration suite (owner):**
```powershell
# Option A — local stack (requires Docker Desktop):
supabase start
supabase db reset          # applies migrations + seed locally
supabase status            # copy API URL, anon key, service_role key
$env:MNEMOS_TEST_SUPABASE="1"
$env:SUPABASE_URL="http://127.0.0.1:54321"
$env:SUPABASE_ANON_KEY="<local anon key>"
$env:SUPABASE_SERVICE_KEY="<local service_role key>"
cd backend; uv run pytest -m integration

# Option B — remote TEST project (never production):
supabase link --project-ref <ref>
supabase db push           # review migrations first; non-destructive
# set the same env vars with the remote URL/keys, then run pytest -m integration
```

## 9. Known platform considerations

- Free tier: 500 MB DB, 1 GB Storage, project pausing after ~1 week inactivity (verify
  current limits at provisioning; they change). Corpus size must be checked against them.
- Managed latency: NFR-001 traces must separate DB/provider latency from pipeline time.
- Exit path: plain PostgreSQL + pgvector schema; migrations portable to any Postgres host.

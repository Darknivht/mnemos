# ADR-009 — Supabase access architecture and authentication verification

- **Date:** 2026-11-19
- **Status:** Accepted (Phase 1B)

## Context

Phase 1B establishes real Supabase integration: identity, foundational tables,
RLS, storage and a repository layer. ADR-001 fixed the platform; this ADR fixes
*how the application talks to it*. Constraints: no service-role key in the
browser; no trusted frontend-supplied user ids; agents never execute SQL;
migrations are the only schema path.

## Decision

1. **Server-side access via `supabase-py` (PostgREST)**, not a direct Postgres
   driver. Rationale: user-scoped requests carry the user's JWT, so **RLS
   applies to every backend query** exactly as it does to browser queries —
   one authorization model, not two. A direct SQL connection would bypass RLS
   and require re-implementing ownership checks in SQL.
2. **Two client modes** (`integrations/supabase/client.py`):
   - `user_client(settings, access_token)` — anon key + user JWT; the default
     for all user-request paths.
   - `privileged_client(settings)` — service-role; only reviewed server
     procedures (e.g. future signed-URL admin tasks). Never a route default.
3. **Token verification** (`integrations/supabase/auth.py`): PyJWT verifies
   Supabase access tokens server-side. HS256 via `SUPABASE_JWT_SECRET` (legacy
   projects) or ES256/RS256 via the project JWKS endpoint (current signing
   keys), selected by the token header. Audience `authenticated`, expiry and
   signature enforced; `sub` becomes the only source of user identity.
4. **Layering**: routes → `WorkspaceService` → repository interfaces
   (`db/repository.py`) → `SupabaseWorkspaceRepository` /
   `SupabaseProfileRepository`. Services enforce ownership on top of RLS
   (defence in depth); hidden rows surface as `NotFound`, never as permission
   hints. PostgREST errors are translated to typed domain errors.
5. **Frontend auth**: supabase-js session management (persisted, auto-refresh)
   in `AuthProvider`; the access token is attached to backend calls; the
   backend re-verifies it. Unconfigured Supabase is an honest visible state,
   never a fake login.
6. **Foundational schema only**: `profile`, `workspace`, `workspace_member`,
   `user_preference` + private `documents` bucket. Membership exists so RLS is
   membership-based from day one (owner row trigger-maintained, undeletable via
   API). Knowledge entities are deferred to their milestones.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Direct Postgres (asyncpg/SQLAlchemy) server-side | Bypasses RLS; duplicates authorization logic; connection/secret management overhead; PostgREST + JWT keeps one policy model |
| Trusting `apikey` + frontend user id | Violates NFR-005; trivially forgeable |
| Verifying tokens via `auth.get_user()` network call per request | Extra latency + availability coupling; cryptographic verification is local and standard |
| Owner-only RLS (no membership table) | Simpler today, but every future policy would need rewriting for sharing; membership is one small table now |
| Speculative full blueprint schema now | Violates the directive: no premature knowledge tables |

## Consequences

- One authorization model (RLS) across browser and backend; negative tests
  cover both paths.
- `supabase-py` adds dependency surface (postgrest/storage3/auth/realtime);
  pinned `<3`, lockfile committed. Realtime/websockets are unused so far.
- Deprecation warnings from supabase-py internals (timeout/verify params) are
  upstream; tracked, harmless, revisit on next bump.
- Integration tests require a real stack; they skip with stated reasons when
  unavailable (no fake passes).

**Replaceability:** repositories are interfaces; a different data backend
means new implementations, not service/route changes.

## Verification

Phase 1B: 20 new backend unit/API tests (token verification incl. expired/
wrong-audience/wrong-signature, auth boundary 401/503, ownership service rules);
11 integration tests written for RLS/storage isolation — **skipped locally:
no Docker, no remote credentials** (reported honestly, run instructions in
docs/SUPABASE.md). Migrations reviewed, non-destructive, not applied remotely.

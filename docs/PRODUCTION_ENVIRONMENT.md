# PRODUCTION_ENVIRONMENT.md — MNEMOS (Phase 6A/6C)

## Environment separation
| Environment | APP_ENV | Purpose | Secrets |
|---|---|---|---|
| Local dev | development | `uvicorn --reload`, Vite dev server | local `.env` (git-ignored) |
| Test | test | offline suites; no real credentials | none required |
| Production | production | uvicorn (no reload), static SPA, JSON logs, /docs disabled | operator secret store |

## Required production variables
Backend: `APP_ENV=production`, `FRONTEND_URL` (exact origin), `SUPABASE_URL`,
`SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_KEY` (only if privileged ops needed),
`SUPABASE_JWT_SECRET` (or rely on JWKS), `OPENROUTER_API_KEY`,
`OPENROUTER_MODEL_DEFAULT`, optional `EXPENSIVE_RATE_LIMIT_PER_MINUTE`.

Frontend (build-time, PUBLIC only): `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`,
`VITE_API_BASE_PATH` (empty for same-origin proxy).

**Never** put service-role or OpenRouter keys in `VITE_` variables or the bundle.

## Supabase production checklist
- [ ] Project created; region recorded.
- [ ] Migrations applied (`supabase db push`) — reviewed, non-destructive.
- [ ] `vector` extension confirmed available (pgvector gate, ADR-006).
- [ ] RLS enabled on all tables (migrations enforce); isolation tests run.
- [ ] `documents` bucket private; object policies active.
- [ ] Auth: email/password; redirect URLs include the deployed frontend origin.
- [ ] Password policy ≥8 letters+digits (config.toml).
- [ ] Indexes present (GIN fts, HNSW vector) — created by migration.

## Hosting (compatibility-based, not popularity)
- Backend: any container host running the Dockerfile (single uvicorn worker).
- Frontend: nginx container (SPA + reverse proxy) OR static host + separate API.
- Recommended: single origin via nginx proxy → no CORS complexity.
- Supabase + OpenRouter: managed external services.

## Deployment gates (CI)
Lint, types, unit tests, frontend build, secret scan, migration naming check.
Destructive migrations are FLAGGED and require manual approval — never auto-applied.

## Verification after deploy (honest: requires live credentials)
Landing loads → register/login → workspace → upload → ready → ask → evidence →
correct → history → conflict → direct specialist → mobile. Record actual results;
a successful deploy command is NOT proof of a working deployment.

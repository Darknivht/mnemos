# docs/ENVIRONMENT.md — Environment Variable Reference

Two configuration surfaces, deliberately separated:

1. **Root `.env`** — read by the backend (pydantic-settings). Contains server-side secrets.
   Template: `.env.example`. Git-ignored.
2. **`frontend/.env.local`** — read by Vite. Only `VITE_`-prefixed PUBLIC values.
   Template: `frontend/.env.example`. Git-ignored.

**Never put a secret in a `VITE_` variable** — Vite embeds it in the browser bundle.
All template values are placeholders; the backend treats placeholders as "not configured"
(tested), so Phase 0 runs safely without real credentials.

## Application

| Variable | Surface | Required | Default | Description |
|---|---|---|---|---|
| `APP_ENV` | backend | no | `development` | `development` \| `test` \| `production`. Production disables `/docs`. |
| `LOG_LEVEL` | backend | no | `INFO` | DEBUG/INFO/WARNING/ERROR/CRITICAL (case-insensitive). |
| `BACKEND_HOST` | backend | no | `127.0.0.1` | Bind host for uvicorn. |
| `BACKEND_PORT` | backend | no | `8000` | Bind port (1–65535, validated). |
| `FRONTEND_URL` | backend | no | `http://localhost:5173` | Sole CORS-allowed origin. |

## Supabase

| Variable | Surface | Required | Default | Description |
|---|---|---|---|---|
| `SUPABASE_URL` | backend | for DB features (Phase 1+) | empty | `https://<ref>.supabase.co`. Empty ⇒ integration reported `not_configured`. Placeholder URLs are rejected at startup. |
| `SUPABASE_ANON_KEY` | backend | for DB features | placeholder | Public anon/publishable key. Safe with RLS. |
| `SUPABASE_SERVICE_KEY` | backend | only for privileged ops | placeholder | **Server-only secret; bypasses RLS.** Never frontend, never logged. |
| `SUPABASE_JWT_SECRET` | backend | for HS256 token verification | placeholder | Legacy project JWT secret (server-only). Current projects verify via JWKS; either suffices (ADR-009). |
| `VITE_SUPABASE_URL` | frontend | for auth/data UI (Phase 1+) | placeholder | Same project URL (public). |
| `VITE_SUPABASE_ANON_KEY` | frontend | for auth/data UI | placeholder | Same anon key (public by design). |
| `VITE_API_BASE_PATH` | frontend | no | `/api` | Backend base path; dev server proxies it to `127.0.0.1:8000`. |

Where to find values: Supabase Dashboard → Project Settings → API. Local development:
`supabase status` prints local URL/keys (development-only values, not production secrets).

## OpenRouter (server-side only)

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENROUTER_API_KEY` | for model calls (Phase 3+) | placeholder | From https://openrouter.ai/keys. Never leaves the server. |
| `OPENROUTER_BASE_URL` | no | `https://openrouter.ai/api/v1` | API base (validated http/https). |
| `OPENROUTER_MODEL_DEFAULT` | before first model call | **empty** | Model id, e.g. `vendor/model`. Empty by design (TD-11 deferred). |
| `OPENROUTER_MODEL_RETRIEVAL` | no | empty | Optional per-specialist override; falls back to default. |
| `OPENROUTER_MODEL_MEMORY` | no | empty | Optional override. |
| `OPENROUTER_MODEL_VERIFICATION` | no | empty | Optional override. |
| `OPENROUTER_TIMEOUT_SECONDS` | no | `60` | Per-call timeout (>0, validated). |
| `OPENROUTER_MAX_RETRIES` | no | `3` | Bounded retries (0–10, validated). |

## What the owner must provide (manual)

| Item | When | Where it goes |
|---|---|---|
| Supabase project URL + anon key | before Phase 1 | `.env` and `frontend/.env.local` |
| Supabase service-role key | only if privileged ops needed | `.env` only |
| OpenRouter API key (+ spending limit) | before Phase 3 (or approved connectivity test) | `.env` only |
| Model identifiers | after TD-11 feasibility selection | `.env` only |
| GitHub remote | to run CI remotely | `git remote add origin …` |

## Validation behaviour (implemented and tested in Phase 0)

- Invalid enum/port/timeout/retry values ⇒ startup `ValidationError` (fail fast, NFR-006).
- Placeholder credentials ⇒ integration reported `not_configured`, never silently "working".
- Secrets masked via `SecretStr` in repr and `model_dump()` (NFR-004).
- Frontend `readConfig` trims/normalizes and detects placeholders identically.

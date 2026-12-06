---
title: MNEMOS API
emoji: 🧠
colorFrom: slate
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# MNEMOS API — FastAPI backend on free hardware

Provenance-aware knowledge backend for MNEMOS. This repository is a **deployment
mirror**: it is generated from `backend/` in the MNEMOS source repository by
`scripts/deploy-hf-space.ps1` and must not be edited here — change the source and
re-run the script.

- Health/liveness: `GET /health` · readiness: `GET /ready`
- API surface: `/api/v1` (`/docs` is disabled when `APP_ENV=production`)
- Listens on the single port Spaces exposes: **7860**
- Embedding weights are baked into the image at build time (ADR-011)

## Configuration

Set these in **Settings → Variables and secrets** (runtime values, never build
args). `.env` is not read on Spaces; the process reads injected environment
variables, and `mnemos.config` fails fast on a bad value.

| Variable | Kind | Notes |
|---|---|---|
| `APP_ENV` | variable | `production` — JSON logs, `/docs` off |
| `FRONTEND_URL` | variable | exact browser origin allowed by CORS |
| `LLM_PROVIDER` | variable | `openrouter` (default) or `google` |
| `SUPABASE_URL` | variable | `https://<ref>.supabase.co` |
| `SUPABASE_ANON_KEY` | secret | public by design, still keep it as a secret |
| `SUPABASE_SERVICE_KEY` | secret | **server-side only**, bypasses RLS |
| `SUPABASE_JWT_SECRET` | secret | legacy HS256 token verification |
| `OPENROUTER_API_KEY` / `GOOGLE_API_KEY` | secret | server-side only |
| `OPENROUTER_MODEL_DEFAULT` / `GOOGLE_MODEL_DEFAULT` | variable | a model verified in the feasibility check; never hardcoded |

No secret is ever prefixed `VITE_` or shipped to the browser: model calls and
privileged database access happen only in this process (FR-064, NFR-004).

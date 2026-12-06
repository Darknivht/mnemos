# DEPLOYMENT_GUIDE.md — MNEMOS Prototype

Single-process backend + static frontend + managed Supabase (NFR-008).
No microservices, no queues (not justified at prototype scale).

## Components

- **Backend**: FastAPI (uvicorn), Python 3.12, `uv` lockfile.
- **Frontend**: React SPA built by Vite; served as static files (any host).
- **Database/Auth/Storage**: Supabase managed PostgreSQL 17 + pgvector.
- **Model access**: OpenRouter (server-side key only).
- **Embeddings**: local CPU model (weights cached on first load).

## Steps

1. **Supabase project**: create; note URL, anon key, service key, JWT secret.
2. **Migrations**: `supabase link --project-ref <ref>` then `supabase db push`
   (review first; non-destructive). Or local: `supabase start && supabase db reset`.
3. **Backend env** (`.env`): SUPABASE_URL/ANON_KEY/SERVICE_KEY/JWT_SECRET,
   OPENROUTER_API_KEY, OPENROUTER_MODEL_DEFAULT (after capability check),
   APP_ENV=production, FRONTEND_URL=<deployed origin>.
4. **Run backend**: `uv sync --frozen && uv run uvicorn mnemos.main:app --host 0.0.0.0 --port 8000`.
5. **Frontend env** (`frontend/.env.local`): VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY,
   VITE_API_BASE_PATH=<backend origin> (or same-origin reverse proxy).
6. **Build frontend**: `npm ci && npm run build`; serve `frontend/dist/`.
7. **Reverse proxy** (recommended): one origin serving `/` (static) and
   `/api` + `/health` (backend) — avoids CORS entirely.

## Production notes

- APP_ENV=production disables /docs and enables JSON logs.
- CORS allow-list = FRONTEND_URL only.
- Service key never reaches the browser; only anon key + RLS.
- Embedding model downloads ~90 MB on first use; pre-warm or cache the volume.
- Supabase free tier pauses after inactivity; verify limits vs corpus size.
- Backups: Supabase managed; migrations are the schema source of truth.

## Free hosting (Render) + keep-alive cron

`render.yaml` defines the free plan: `mnemos-api` (Docker, `deploy/render/Dockerfile`)
and `mnemos-web` (static SPA). Supabase remains the database. Free web services
sleep after 15 minutes without traffic, so a cron pings `/health` every 10 minutes.

1. Push the repository to GitHub, then in Render: **New → Blueprint** and select it.
2. Enter the `sync: false` secrets when prompted (Supabase keys, OpenRouter key,
   model id). Set `FRONTEND_URL` / `VITE_API_BASE_PATH` if the service names differ.
3. Create a free HTTP cron at **cron-job.org** (or an UptimeRobot monitor, 5-min
   interval) targeting `https://<api-host>/health`. On a **public** repository,
   `.github/workflows/keepalive.yml` does the same after you set the
   `MNEMOS_HEALTH_URL` Actions variable. GitHub's cron is best-effort and is
   disabled after 60 days without repository activity; on a **private**
   repository the 10-minute schedule exceeds the free Actions minutes.
4. Verify from outside: `/health` returns ok, login works, upload → ask returns
   cited evidence.

Known limits of the free plan:

- 512 MB RAM / 0.1 CPU: the embedding stack runs on ONNX Runtime (~253 MB peak
  measured, ADR-016) leaving room for FastAPI + Supabase, but 512 MB stays tight.
  If the service is killed for memory, use a free host with more RAM (Hugging Face
  Spaces free CPU, Oracle Always Free VM). Cron keeps the service awake; it cannot
  add memory.
- Sleep/cold start still occurs after deploys and after cron gaps; first request
  may take ~30-60 s.
- The static frontend and Supabase free tier have their own limits.

## Verification after deploy

- `GET /health` → ok, integrations configured.
- Sign in, create workspace, upload a text file → status ready.
- Ask a question → grounded answer with evidence (model configured).
- Run integration suite against the project (see docs/SUPABASE.md §8a).

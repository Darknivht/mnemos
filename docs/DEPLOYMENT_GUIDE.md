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

## Verification after deploy

- `GET /health` → ok, integrations configured.
- Sign in, create workspace, upload a text file → status ready.
- Ask a question → grounded answer with evidence (model configured).
- Run integration suite against the project (see docs/SUPABASE.md §8a).

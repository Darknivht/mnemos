# OPERATIONS.md — MNEMOS Operational Runbook (Phase 6C)

Engineering operations only. Commands tested against this project where noted.

## Services
- **backend**: FastAPI/uvicorn, Python 3.12, single process (NFR-008).
- **frontend**: static SPA (nginx in container; any static host otherwise).
- **Supabase**: managed PostgreSQL + Auth + Storage (external).
- **OpenRouter**: external model gateway (server-side key only).
- **Embeddings**: local CPU model in the backend process (no external call).

## Start / stop
```bash
# Local dev (tested)
cd backend && uv run uvicorn mnemos.main:app --reload --port 8000
cd frontend && npm run dev

# Containers (build verified; runtime needs Supabase env)
docker compose up --build
```

## Health & readiness
- `GET /health` — liveness + integration configuration status (no secrets).
- `GET /ready` — configuration-level readiness (`ready` = Supabase configured).
  Deliberately cheap/deterministic; live connectivity is verified by the
  integration suite and deployment checklist, not per-probe network calls.
- Container HEALTHCHECKs hit `/health` (backend) and `/` (frontend).

## Logging
- Structured logs; JSON when `APP_ENV=production`.
- Every request carries `X-Request-ID`; every model call records model id,
  settings, usage, duration in the `step` trace table.
- NEVER logged: secrets, full document text, full prompts. Identifiers only.

## Monitoring queries (Supabase SQL editor)
```sql
-- Recent executions and outcomes
select id, request_type, status, duration_ms, created_at
from interaction order by created_at desc limit 50;

-- Model usage per model (actual recorded tokens)
select model_id, count(*) calls,
       sum((usage->>'prompt_tokens')::int) prompt_tokens,
       sum((usage->>'completion_tokens')::int) completion_tokens
from step where model_id is not null group by model_id;

-- Failed processing sources
select id, title, processing_status, processing_error
from source where processing_status = 'failed';

-- Unresolved conflicts
select id, description, status from conflict where status = 'unresolved';
```
The Memory page surfaces usage; the dashboard surfaces conflicts.

## Cost control
- Rate limit: `EXPENSIVE_RATE_LIMIT_PER_MINUTE` (default 20) on /ask + /upload.
- One verification call per answer; bounded retries (default 3).
- Usage is MEASURED (tokens). Cost is NOT estimated in-app because provider
  pricing is not stored — compute cost externally from recorded tokens × the
  provider's current price. Do not invent billing figures.

## Common incidents → see TROUBLESHOOTING.md and INCIDENT_RESPONSE.md.

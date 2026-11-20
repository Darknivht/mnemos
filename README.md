# MNEMOS

**Design and Implementation of a Provenance-Aware Multi-Agent Personal Knowledge Management and Memory System**

B.Sc. Software Engineering final-year project — Muhammad Auwal Muhammad (MAAUN/23/SWE/0072),
Maryam Abacha American University of Nigeria, Kano.

MNEMOS is a personal knowledge workspace where a user deposits their own documents and notes,
asks questions of them, and receives answers whose **every claim is linked to a specific passage
in a specific document version**. Superseded material is excluded from ordinary retrieval,
conflicting sources are surfaced rather than silently resolved, and questions the corpus cannot
answer produce an explicit insufficient-evidence response — never an invented answer.

## Current development status

**Premium product experience delivered (ADR-014).** A public landing page at
`/` presents MNEMOS with a living 3D knowledge-network hero, an interactive
pipeline demonstration and distinctive feature/agent/evidence/memory sections.
The authenticated application lives at `/app` with a refined dark-first design
system, collapsible sidebar, real-data dashboard and polished conversation,
evidence and memory experiences. All backend contracts, authentication and
APIs are preserved.

The system implements the full research pipeline: provenance-aware ingestion
(text/markdown/PDF/DOCX/notes), deterministic chunking with exact offsets, local
384-d embeddings, hybrid RRF retrieval, grounded claim generation via OpenRouter,
separate claim-level evidence verification, revision-aware memory with corrections
and conflicts, a deterministic four-component orchestrator with direct-specialist
conversations, and a reproducible evaluation framework against a conventional RAG
baseline. See [TRACKER.md](TRACKER.md) for verified vs pending status, and
[docs/EVALUATION_PROTOCOL.md](docs/EVALUATION_PROTOCOL.md) to run the evaluation.

## Technology stack

| Layer | Technology | Notes |
|---|---|---|
| Frontend | React 19 + TypeScript 5.9 + Vite 7 | Vitest 4 + Testing Library; ESLint 10 + Prettier |
| Backend | Python 3.12 + FastAPI | Pydantic v2 settings/validation; managed by `uv` |
| Database | **Supabase** managed PostgreSQL | Auth, Storage, RLS; migrations via Supabase CLI |
| Vector search | pgvector (Supabase extension) | Availability to be verified in Phase 1 (ADR-006) |
| Model access | **OpenRouter** (routing layer, not a model) | No model preselected; identifiers are configuration |
| Testing | pytest 9 (backend), Vitest 4 (frontend) | |
| Quality | ruff + mypy (strict); ESLint + tsc (strict) + Prettier | |
| CI | GitHub Actions | lint → types → tests → build, both stacks |
| Version control | Git (branch `main`) | Conventional-style commits |

Rationale for every choice: [DECISIONS.md](DECISIONS.md) and [docs/adr/](docs/adr/).

## Prerequisites

- **Git** ≥ 2.40
- **Python 3.12** (managed automatically by `uv`; a different system Python is fine)
- **uv** ≥ 0.9 — https://docs.astral.sh/uv/
- **Node.js** ^20.19 or ≥ 22.12 (26.x used in development) and npm
- **Supabase CLI** ≥ 2.x — only needed for database work (`supabase start` also needs Docker)
- A Supabase project and an OpenRouter API key — **not required to run Phase 0 checks**

## Local setup

```powershell
# 1. Install dependencies (backend + frontend)
.\scripts\setup.ps1

# 2. Environment configuration (placeholders are fine for Phase 0)
Copy-Item .env.example .env
Copy-Item frontend\.env.example frontend\.env.local
```

Fill in real values when you have them — see [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).
Never commit `.env` or `.env.local`.

## Development commands

| Task | Command |
|---|---|
| Backend dev server (http://127.0.0.1:8000, docs at `/docs`) | `.\scripts\dev-backend.ps1` |
| Frontend dev server (http://localhost:5173) | `.\scripts\dev-frontend.ps1` |
| All quality checks (mirrors CI) | `.\scripts\check.ps1` |

Per-stack commands:

```powershell
# Backend (from backend/)
uv sync                      # install/sync deps from uv.lock
uv run pytest                # tests
uv run ruff check .          # lint
uv run ruff format .         # format
uv run mypy                  # strict type check

# Frontend (from frontend/)
npm ci                       # install from package-lock.json
npm run test                 # vitest
npm run lint                 # eslint
npm run format               # prettier
npm run typecheck            # tsc --noEmit
npm run build                # production build
```

## Repository structure

```
mnemos/
├── backend/               Python FastAPI application (uv project)
│   ├── src/mnemos/        application package
│   │   ├── config.py      validated environment configuration
│   │   ├── main.py        app factory, lifecycle, /health
│   │   ├── logging.py     structured logging + request-id context
│   │   ├── errors.py      typed domain errors
│   │   ├── middleware.py  request correlation + access logging
│   │   ├── contracts/     shared Pydantic API contracts (source of truth)
│   │   ├── api/           versioned routers (/api/v1) + error envelope
│   │   ├── services/      business operations, transactions (future)
│   │   ├── db/            repositories — the ONLY database access path (1B)
│   │   ├── integrations/  OpenRouter adapter (future, Phase 3)
│   │   └── agents/        orchestrator + 3 specialists (future, Phase 3)
│   └── tests/             unit/, api/ (+ integration/, contracts/ later)
├── frontend/              React + TypeScript application (Vite)
│   └── src/
│       ├── app/           ThemeProvider, ErrorBoundary, navigation model
│       ├── components/    layout/ (AppShell, PageHeader), ui/ primitives
│       ├── pages/         route pages (Home status check; more in 1C)
│       ├── lib/           ApiClient, contracts mirror, supabase factory
│       └── styles/        design tokens + global styles
├── supabase/              CLI project: config.toml, migrations/, seed.sql
├── docs/                  SUPABASE.md, OPENROUTER.md, SECURITY.md, ENVIRONMENT.md, adr/
├── scripts/               setup / check / dev PowerShell scripts
├── .github/workflows/     CI
├── chapters/, MNEMOS/, proposal.txt, guide.txt, MAAUN_*.pdf
│                          authoritative academic documents (tracked, read-only)
└── *.py, *.docx, render*/ one-off academic artifact tooling (untracked, preserved)
```

The pre-existing FYP documents and document-building scripts in the root are **preserved
untouched**; the one-off scripts and generated binaries are deliberately untracked (see
`.gitignore`). Application code lives only in `backend/`, `frontend/`, `supabase/`, `scripts/`.

## Supabase setup (overview)

1. Create a project at https://supabase.com/dashboard (manual step — credentials required).
2. Copy the project URL and anon key into `.env` and `frontend/.env.local`.
3. Keep the service-role key server-side only (`.env`), never in `VITE_` variables.
4. Local development: `supabase start` (requires Docker); migrations in `supabase/migrations/`.
5. **No production tables exist yet** — schema design and RLS happen in Phase 1.

Full strategy: [docs/SUPABASE.md](docs/SUPABASE.md).

## OpenRouter setup (overview)

1. Create an API key at https://openrouter.ai/keys.
2. Put it in `.env` as `OPENROUTER_API_KEY` (server-side only; never sent to the browser).
3. Model identifiers (`OPENROUTER_MODEL_*`) stay **empty until a model is selected** through
   feasibility checks — the application is not bound to any model.
4. No paid model calls are made in Phase 0.

Full strategy: [docs/OPENROUTER.md](docs/OPENROUTER.md).

## Documentation

| Document | Purpose |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Approved architecture, boundaries, data flow |
| [REQUIREMENTS.md](REQUIREMENTS.md) | Requirement register with stable IDs and traceability |
| [RULES.md](RULES.md) | Engineering constitution (binding rules) |
| [AGENTS.md](AGENTS.md) | Instructions for AI coding agents |
| [DECISIONS.md](DECISIONS.md) | ADR index; individual ADRs in [docs/adr/](docs/adr/) |
| [TRACKER.md](TRACKER.md) | Live project status |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Workflow, commits, review, testing |
| [CHANGELOG.md](CHANGELOG.md) | Change history |
| [docs/SECURITY.md](docs/SECURITY.md) | Security baseline |
| [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md) | Every environment variable explained |
| `MNEMOS/MNEMOS_Software_Implementation_Blueprint.md` | Authoritative engineering specification |
| `proposal.txt`, `chapters/`, MAAUN guide | Authoritative academic documents |

## Honesty note

This project reports results as observed. No accuracy figure, benchmark or evaluation claim
exists yet, because no implementation or measurement has taken place (blueprint §0.3.7).

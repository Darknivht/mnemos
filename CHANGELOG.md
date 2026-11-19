# Changelog

All notable changes to MNEMOS are recorded here.

Convention: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) style, grouped as
`Added / Changed / Fixed / Removed / Security / Documentation`, newest first. Entries are
written per verified increment (not per commit), reference requirement IDs where applicable,
and never claim unverified functionality. Version numbers stay `0.0.x` until the first
product increment; the project does not use semantic-release automation.

## [Unreleased]

### Added — Phase 0: engineering foundation (2026-11-19)

- Git repository initialized on `main`; existing academic artifacts preserved untouched
  (ADR-005).
- Backend foundation: Python 3.12 + FastAPI app factory, validated environment configuration
  (`SecretStr` masking, placeholder detection, fail-fast validation), `/health` endpoint
  reporting integration configuration status without secrets (FR-064/065 foundation,
  NFR-004/006).
- Frontend foundation: React 19 + TypeScript 5.9 + Vite 7; typed config validation, backend
  API client, Supabase browser-client factory (anon key only), Phase 0 status page.
- Supabase CLI project (`supabase/config.toml`, migrations directory + conventions, empty
  seed policy). No schema created (ADR-001).
- OpenRouter configuration schema and integration strategy; no adapter code, no paid calls
  (ADR-004).
- Environment templates: `.env.example`, `frontend/.env.example`; secret git-exclusions.
- Quality tooling: ruff (incl. security rules) + mypy strict; ESLint 10 + Prettier + tsc
  strict; lockfiles (`uv.lock`, `package-lock.json`).
- Testing foundation: 25 backend tests (pytest) + 13 frontend tests (Vitest/Testing Library),
  all passing.
- CI: GitHub Actions workflow (lint → typecheck → tests → build, both stacks).
- Developer scripts: `setup.ps1`, `check.ps1`, `dev-backend.ps1`, `dev-frontend.ps1`.

### Documentation

- Control documents: README, AGENTS, RULES, ARCHITECTURE, REQUIREMENTS (full FR/NFR/SC
  register with traceability), DECISIONS + ADR-001…006, TRACKER, CONTRIBUTING, CHANGELOG.
- Strategy documents: docs/SUPABASE.md, docs/OPENROUTER.md, docs/SECURITY.md,
  docs/ENVIRONMENT.md.

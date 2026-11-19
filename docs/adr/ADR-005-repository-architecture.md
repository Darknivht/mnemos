# ADR-005 — Repository architecture: layered monorepo, academic files preserved

- **Date:** 2026-11-19
- **Status:** Accepted

## Context

The working directory already contained the FYP's academic artifacts: proposal, chapters,
blueprint, MAAUN guide, ~40 one-off document-building scripts, rendered figures and DOCX/PDF
outputs. No Git repository existed. The system is single-process (NFR-008) with one
developer plus AI agents; the directive requires clear separation of frontend, backend,
migrations, tests, scripts, docs and configuration without arbitrary template structure.

## Decision

1. **One repository (monorepo)** initialized in place on branch `main`. Separate repos per
   stack would fragment traceability for a single-process system.
2. **Top-level layout**: `backend/` (uv Python project), `frontend/` (npm Vite project),
   `supabase/` (CLI project: config, migrations, seed), `docs/` (+ `docs/adr/`), `scripts/`
   (PowerShell dev wrappers), `.github/workflows/` (CI), root control documents.
3. **Backend layering**: `api → services → db`, plus `integrations/` (external adapters) and
   `agents/` (the four components). Package docstrings state each layer's future
   responsibility; no empty purposeless directories.
4. **Academic preservation**: existing files are never moved, edited or deleted.
   Authoritative text documents (`proposal.txt`, `guide.txt`, `chapters/*.md`,
   `MNEMOS/*.md`, MAAUN guide PDF) are tracked read-only. One-off scripts, generated
   binaries and render outputs stay on disk but are git-ignored (root-level ignore rules),
   keeping application history clean without destroying user work.
5. **Tests**: backend `tests/unit`, `tests/api` now; `integration`, `contracts` added with
   their phases. Frontend tests colocated `*.test.ts(x)`.
6. **Tooling roots**: each stack owns its manifest/lockfile/config; root owns only documents
   and cross-stack scripts. The pre-existing root `package.json` (figure renderer) is left
   untouched and untracked.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Fresh subdirectory repo (e.g. `app/`) | Splits the project from its authoritative documents; user said everything lives here |
| Moving academic files into `docs/academic/` | Modifies user work without need; breaks existing script paths |
| Polyrepo (frontend/backend/db) | Cross-repo contract drift; overhead with no deployment benefit at this scale |
| Nx/Turborepo monorepo tooling | Two stacks, one developer — plain directories + scripts are sufficient; avoid premature abstraction |
| Tracking everything including binaries | Pollutes history with regenerable artifacts and one-off scripts; contradicts clean-history requirement |

## Consequences

- Clean application history; academic corpus preserved byte-for-byte.
- The root ignore rules are deliberately broad for legacy files; new application code must
  live in the designated directories (RULES §2) or it will be ignored — documented in
  AGENTS.md/CONTRIBUTING.md.
- CI paths filter per stack; scripts keep local and CI commands identical.
- Risk: if the owner later wants academic artifacts versioned, the ignore block can be
  lifted in one commit (nothing is lost).

**Replaceability:** layout is conventional; reorganization is mechanical if scale demands.

## Verification

Phase 0: `git init` performed; `git status` shows only intended foundation files staged;
legacy files verified present and untracked; checks pass from clean checkout commands.

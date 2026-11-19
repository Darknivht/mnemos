# ADR-002 — Frontend: React 19 + TypeScript 5.9 + Vite 7

- **Date:** 2026-11-19
- **Status:** Accepted

## Context

TD-06 requires a frontend supporting one-action evidence inspection (FR-076), claim-level
linking (FR-071), side-by-side conflict display (FR-074) and responsive use. The directive
specifies a React-based responsive application. The stack must be stable, well-documented,
and testable on a CPU-only dev machine.

## Decision

- **React 19.3** with **TypeScript ~5.9.3** (strict, `noUncheckedIndexedAccess`).
- **Vite 7.3** dev server/build; `@vitejs/plugin-react` 5.x (Babel-based, avoids Vite 8's
  rolldown peer requirements).
- **Vitest 4.1** + **@testing-library/react 16** + jsdom for tests.
- **ESLint 10** (flat config) + typescript-eslint 8 + react-hooks/react-refresh plugins;
  **Prettier 3** for formatting.
- **@supabase/supabase-js 2.x** browser client factory (anon key only; RLS-protected).
- TypeScript pinned to 5.9 (not 7.x): typescript-eslint 8.73 supports `<6.1`; 5.9 is the
  mature, fully-supported line. Revisit when the tooling chain supports newer majors.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Next.js | SSR/server components add complexity with no requirement; SPA + FastAPI is simpler and matches single-process serving later |
| Vue/Svelte | Directive specifies React; ecosystem familiarity and supabase-js examples favour React |
| CRA | Deprecated |
| Vite 8 + plugin-react 6 | Newest major pulls optional rolldown/oxc peers; Vite 7 is the stable, boring choice (recorded, revisit later) |
| Jest | Vitest shares Vite config/transform; faster setup, same Testing Library API |

## Consequences

- Strict typing catches contract drift early; contract tests (Phase 3) will mirror backend
  Pydantic models.
- Dev server proxies `/api` → backend, so no hardcoded backend origin in the bundle.
- Only `VITE_`-prefixed public config reaches the browser; secrets never do (FR-064).
- Risk: React 19 is recent but stable and the Testing Library chain supports it; pinned
  lockfile makes builds reproducible (NFR-011).

**Replaceability:** UI framework is replaceable behind the JSON API; no frontend logic owns
business rules.

## Verification

Phase 0 checks executed: eslint, prettier, tsc, vitest (13 tests), production build — all pass.

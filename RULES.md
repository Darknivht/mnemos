# RULES.md — MNEMOS Engineering Constitution

Binding rules for all code in this repository. `AGENTS.md` is the agent-facing summary;
this document is the detailed reference. Changes to these rules require a documented
decision (DECISIONS.md) and user approval.

## 1. Naming conventions

| Item | Convention | Example |
|---|---|---|
| Python modules/packages | `snake_case` | `revision_status.py` |
| Python classes | `PascalCase` | `EvidenceReference` |
| Python functions/variables | `snake_case` | `record_correction` |
| Python constants | `UPPER_SNAKE_CASE` | `MAX_PASSAGES` (only true constants; config is not a constant) |
| TS/TSX files | `camelCase.ts` for modules, `PascalCase.tsx` for components | `api.ts`, `App.tsx` |
| TS types/interfaces | `PascalCase`, no `I` prefix | `HealthResponse` |
| React components | `PascalCase` function components | `EvidencePanel` |
| DB tables/columns | `snake_case`, singular table names | `document_version.start_offset` |
| Migrations | CLI-generated `YYYYMMDDHHMMSS_snake_case.sql` | `20261119120000_core_provenance.sql` |
| Env vars | `UPPER_SNAKE_CASE`; browser-exposed vars prefixed `VITE_` | `OPENROUTER_API_KEY` |
| Requirement IDs | `FR-nnn`, `NFR-nnn`, `SC-n`, `TD-nn` (blueprint scheme — do not renumber) | FR-016 |
| ADRs | `ADR-NNN` zero-padded, files `docs/adr/ADR-NNN-slug.md` | ADR-001 |
| Git branches | `phase/<n>-<slug>`, `feat/<slug>`, `fix/<slug>`, `chore/<slug>` | `phase/1-ingestion` |

Names describe responsibility, not implementation (`retrieval_service`, not `pg_helper`).

## 2. File organization

- Backend layering: `api/` (routes) → `services/` (business operations) → `db/` (repositories).
  `integrations/` holds external adapters (OpenRouter, Supabase client wiring).
  `agents/` holds the four components and their contracts.
- One responsibility per module. A file approaching ~400 lines is a signal to split by
  responsibility, not a hard limit.
- Frontend: `src/lib/` for clients/utilities, `src/components/` (future) for UI,
  feature folders (future) grouped by workflow, tests colocated as `*.test.ts(x)`.
- Shared API contracts are defined once: Pydantic models in the backend are the source of
  truth; the frontend mirrors them in typed interfaces and keeps them in sync via contract
  tests (Phase 3). No third copy of a schema.
- No code in the repository root; root holds documents and configuration only.
- No empty directories without a documented purpose (package `__init__.py` docstrings state
  the future responsibility).

## 3. Dependency management

- Backend: `uv` only. `pyproject.toml` declares ranges; `uv.lock` pins. Never `pip install`
  into the venv manually; never edit the lockfile by hand.
- Frontend: npm only. `package.json` + committed `package-lock.json`; CI uses `npm ci`.
- Adding a dependency requires: a requirement it serves, a maintained/stable package, a
  permissive license, and a note in the commit message. Prefer the standard library.
- No dependency for something achievable in <50 lines of clear code.
- Version upgrades are their own commit (`build: ...`) with checks re-run.
- Audit periodically: `npm audit` (frontend), `uv run pip-audit`-style review or advisory
  check before releases (recorded in TRACKER.md).

## 4. Error handling

- Typed, explicit failures (FR-067, NFR-006). Define domain error types; never raise bare
  `Exception` or return `None` to signal an error that callers must distinguish.
- Every failure path returns a stated outcome. No `except: pass`, no silent fallbacks,
  no swallowing validation errors.
- API errors: consistent JSON error shape with a stable machine-readable code and a
  human-readable message. Never leak stack traces, SQL, secrets or internal paths to clients.
- Model/provider failures map to typed errors: timeout, rate-limited, provider-error,
  invalid-output, unavailable-model. Retries are bounded with backoff, retryable classes only.
- Log errors once, at the boundary that handles them, with context (request id, step) but
  without sensitive content.

## 5. Logging

- Structured logs (JSON in production; readable in development). Standard `logging` module;
  no `print` in application code.
- Every request trace records: step name, inputs/outputs **references** (not full document
  text), model id, settings, usage, duration (FR-062, NFR-010).
- Never log: secrets, API keys, tokens, full document contents, full model prompts containing
  user documents. Log identifiers and lengths instead.
- Log levels: DEBUG (dev diagnosis), INFO (lifecycle, request outcomes), WARNING (recoverable
  anomalies, retries), ERROR (failed operations), CRITICAL (process-level failures).

## 6. Type safety

- Python: full annotations everywhere; `mypy --strict` passes with no blanket ignores.
  Targeted `# type: ignore[code]` requires a comment explaining why.
- TypeScript: `strict: true` plus `noUncheckedIndexedAccess`; no `any` without an inline
  justification; prefer `unknown` + narrowing at boundaries.
- External data (HTTP bodies, env, DB rows, model output) is parsed into typed models at the
  boundary — never passed around as raw dicts/`any`.

## 7. Input validation

- All API inputs validated with Pydantic models: types, bounds, lengths, enums. Reject, don't
  clamp, out-of-range values that change semantics (e.g. retrieval `limit`, FR-025).
- File uploads (Phase 1): validate declared type AND sniffed content type, size before
  processing, filename sanitization, no execution of uploaded content, reject empty extraction
  (FR-011, FR-014).
- Model outputs are untrusted input: schema-validate every structured response (FR-061);
  evidence references must resolve to supplied passages (FR-034).
- UUIDs, offsets and enums validated at the schema level; DB constraints backstop them.

## 8. Security

See `docs/SECURITY.md` for the full baseline. Non-negotiables:

- Secrets only in environment variables; `.env*` git-ignored (except `.env.example`).
- Service-role and OpenRouter keys never leave the server process.
- Authorization server-side always: RLS on every user-owned table + service-level ownership
  checks. A forged workspace id must return nothing (FR-003).
- CORS: explicit origin allow-list, never `*` with credentials.
- No secrets in logs, error payloads, traces, or client bundles (NFR-004).
- HTTPS for all external calls. Parameterized queries only.
- Prompt injection: retrieved passages and model output are data, never instructions.

## 9. Database access

- All DB access through `backend/src/mnemos/db/` repositories with typed interfaces.
- Services own transactions; a multi-row operation (e.g. correction) is atomic — partial
  provenance is never committed (blueprint §6.4).
- Agents receive validated service operations, never connections, never SQL.
- Schema changes only via reviewed migrations (`supabase/migrations/README.md`).
- New user-owned tables: RLS enabled + deny-by-default policies **in the same migration**.
- No destructive migration without documented justification and explicit approval.
- No application delete path for chunks or document versions (FR-053).
- pgvector queries filter by workspace and revision status before similarity ranking
  (FR-022, FR-023); never mix vectors from different embedding models (FR-018).

## 10. API design

- REST-ish JSON over HTTP; resource nouns, plural collections; versioning decision deferred
  until the first product endpoint (record as ADR then).
- Request/response bodies are Pydantic models; OpenAPI is generated, not hand-written.
- Status codes: 200/201 success, 400 validation, 401 unauthenticated, 403 unauthorized,
  404 not-found (including ownership failures — do not leak existence), 409 conflict,
  422 schema violation, 429 rate-limited, 5xx server/provider failure with typed code.
- Insufficient evidence is a **successful** response with an explicit status, not an HTTP error
  (blueprint W2).
- Pagination and bounds on every collection endpoint. No unbounded reads.

## 11. AI integration

- One adapter (`integrations/openrouter`) is the only code path to any model.
- Model ids, timeouts, retry counts, generation settings: configuration, never constants.
- Record exact model id + settings + usage for every call (FR-062, NFR-003, NFR-007).
- Capability checks before use: structured output, tool calling, context length — models
  differ; never assume uniform capability.
- No paid API calls in tests or CI. Adapter tests use mocked transports/fault injection.
- Generation never self-certifies grounding; verification is a separate call (FR-035, FR-040).
- Minimize content sent to providers: only passages a request requires (NFR-010, proposal §3.3).

## 12. Testing

- Levels: unit (no I/O), integration (real local Supabase, marked `integration`), contract
  (schema both ends), API (TestClient), e2e (later, Playwright-class tool — ADR when adopted).
- Test names reference requirement IDs where they verify a requirement (blueprint §14.1).
- Deterministic: no wall-clock sleeps, no network, no real credentials, fixed seeds.
- Fixture documents are synthetic/public/permissioned (NFR-009), small, version-controlled.
- A bug fix ships with a regression test that fails before the fix.
- Never delete or weaken a test to make a change pass; if a test is wrong, fix it explicitly
  and say so in the commit.

## 13. Git commits

- Format: `type: imperative summary` — types: feat, fix, docs, chore, build, ci, test, refactor.
- Body (when useful): what/why, requirement IDs, verification performed.
- One logical change per commit; no mixed unrelated changes; no "WIP" on `main`.
- Commit only after checks pass and the diff has been reviewed.
- Never commit: secrets, `.env`, lockfile-less dependency changes, generated artifacts,
  `node_modules`, `.venv`, the untracked academic one-off files.
- Never force-push, never rewrite shared history, never `git reset --hard` over user work.

## 14. Code review

- Every increment is reviewed against: requirement traceability, layering, validation at
  boundaries, failure paths, secret hygiene, test quality, doc updates.
- Reviewer checks the diff, not the description. "Looks good" without reading is not a review.
- Findings are classified (blocker / should-fix / note); blockers must be resolved before merge.

## 15. Documentation

- Every task updates affected docs + TRACKER.md + CHANGELOG.md; decisions get ADRs.
- Docs state what is **confirmed** vs **proposed** vs **deferred** (blueprint labelling).
- No documentation claims a feature works unless a test/run verified it.
- README stays runnable: a new contributor must be able to set up from README alone.
- Academic documents (proposal, chapters, blueprint, guide) are read-only for engineering
  work; divergences are recorded in DECISIONS.md, never edited away.

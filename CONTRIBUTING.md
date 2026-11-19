# CONTRIBUTING.md — Development Workflow

MNEMOS is a final-year project developed by one owner with AI coding agents. The workflow
is deliberately team-grade so the codebase stays maintainable and the evaluation
reproducible. Binding rules: [RULES.md](RULES.md); agent summary: [AGENTS.md](AGENTS.md).

## 1. Before you start

1. Read `TRACKER.md` — work only on the current phase's scope.
2. Read the relevant blueprint section and requirement IDs in `REQUIREMENTS.md`.
3. Set up: `.\scripts\setup.ps1`, then copy the `.env.example` files (see README).
4. If a task requires a decision (new dependency, schema change, divergence from the
   blueprint), record it in `DECISIONS.md`/an ADR **before** implementing.

## 2. Branching

- `main` is always green (checks pass).
- One branch per increment: `phase/1-ingestion`, `feat/evidence-panel`, `fix/offset-drift`,
  `chore/deps-bump`.
- Small increments merge frequently; long-lived branches are avoided.

## 3. Development loop

1. Write/extend the test that names the requirement ID (it should fail first).
2. Implement the smallest change that satisfies it, respecting layering
   (`api → services → db`; agents via services; models via the adapter).
3. Run checks: `.\scripts\check.ps1` (or per-stack commands — README).
4. Update docs: affected documents + `TRACKER.md` + `CHANGELOG.md` (+ ADR if a decision).
5. Review your own diff line by line before committing.

## 4. Commits

Format: `type: imperative summary` (≤72 chars), types: `feat fix docs chore build ci test
refactor`. Body: what/why, requirement IDs, verification performed.

Examples:

```
feat: add chunk provenance capture (FR-016)

Store source id, ordinal, offsets, page label, capture ts and revision
status per chunk. Verified: uv run pytest tests/unit/test_provenance.py
(12 passed), ruff/mypy clean.
```

Rules: one logical change per commit; no secrets, `.env`, generated files, or the untracked
academic root artifacts; never force-push; never rewrite shared history.

## 5. Quality gate (must pass before merge/commit to main)

| Stack | Checks |
|---|---|
| Backend | `uv run ruff check .` · `uv run ruff format --check .` · `uv run mypy` · `uv run pytest` |
| Frontend | `npm run lint` · `npm run format:check` · `npm run typecheck` · `npm run test` · `npm run build` |
| Combined | `.\scripts\check.ps1` |

CI (`.github/workflows/ci.yml`) runs the same checks on push/PR. A red CI blocks merge.

## 6. Testing expectations

- Every requirement addressed ships with a passing test naming its ID (blueprint §14).
- No fake/tautological tests; no coverage claims without running the suite.
- Tests are offline and deterministic: no real credentials, no paid API calls, no network.
  Supabase-dependent tests are marked `integration` and run against the local CLI stack.
- Bug fixes include a regression test that fails before the fix.

## 7. Database changes

- Only via `supabase migration new <description>`; review against `docs/SUPABASE.md`.
- RLS policies ship in the same migration as any new user-owned table.
- Destructive changes need documented justification + explicit owner approval.
- Never edit an applied migration; never make dashboard-only schema changes.

## 8. Review checklist

- [ ] Requirement IDs referenced; scope matches current phase
- [ ] Layering respected; no direct DB access from routes/agents; no SQL from agents
- [ ] All external input validated at boundaries; failure paths explicit
- [ ] No secrets in code/logs/payloads; no new `VITE_` secret
- [ ] Tests meaningful, offline, passing; checks green
- [ ] Docs + TRACKER + CHANGELOG updated; decisions recorded
- [ ] Diff contains no unrelated changes or generated artifacts

## 9. Completion reporting

Every increment ends with a report: files changed, why, checks run **with actual outcomes**,
tests added (IDs), docs updated, commit hashes, limitations, next step. Failures are stated,
not hidden. Do not begin the next phase without explicit owner approval.

## 10. Academic consistency

The proposal, chapters, blueprint and MAAUN guide are authoritative and read-only for
engineering work. Any implementation divergence is recorded in `DECISIONS.md` and surfaced
to the owner (and supervisor where scope is affected). No fabricated results, ever.

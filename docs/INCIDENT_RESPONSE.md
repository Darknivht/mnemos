# INCIDENT_RESPONSE.md — MNEMOS (Phase 6C)

Proportionate prototype runbook. Severity follows the QA classification.

## Severity
- **P0**: credential exposure, cross-user data leak, data loss.
- **P1**: core workflow down (auth, ingestion, ask).
- **P2**: important feature degraded (verification, memory UI).
- **P3**: minor visual/usability.

## P0 — suspected credential exposure
1. Rotate the exposed key immediately at the provider (Supabase / OpenRouter).
2. Remove from any committed location; if in Git history, treat as compromised
   regardless of removal (rotate first).
3. Audit access logs for misuse during the exposure window.
4. Record the incident, rotation time and impact; notify affected users if data
   was accessed.

## P0 — cross-user access suspected
1. Reproduce with two test accounts (integration suite `test_rls_isolation`).
2. If RLS policy gap: fix in a NEW migration (never edit applied ones), deploy,
   re-run isolation tests.
3. Review `interaction`/`step` traces for unauthorized reads.

## P1 — model provider outage
1. Confirm via `/health` (openrouter configured) + a manual adapter call.
2. Answers degrade to typed errors / `unverified` — NEVER fabricated success.
3. Communicate status; retry when provider recovers; no infinite retry loops.

## P1 — ingestion failures spike
1. Query `source where processing_status='failed'` for `processing_error`.
2. Common: unsupported/scanned PDFs, oversize files, embedding load failure.
3. Fix cause; re-upload (idempotent by content hash — no duplicates).

## P2 — verification failing
1. Check OpenRouter quota/model capability (structured output support).
2. Answers remain `unverified`, not `supported` — correct behaviour.
3. Adjust model/config; re-run a known case.

## Post-incident
- Record timeline, root cause, fix, and prevention in the project log.
- Add a regression test for the failure mode where feasible.
- Update KNOWN_ISSUES.md if a limitation remains.

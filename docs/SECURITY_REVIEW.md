# SECURITY_REVIEW.md — Phase 4C Proportionate Checks

Prototype posture; **no enterprise certification claimed**. Checks below are
either executed (offline) or written and pending infrastructure (stated).

## Executed (offline, deterministic)

| Check | Mechanism | Result |
|---|---|---|
| Secret masking | SecretStr repr/dump tests | ✅ pass |
| No secrets in health/errors | API tests assert absence | ✅ pass |
| CORS explicit origin | tests | ✅ pass |
| Auth boundary (401/503) | token verification + route tests | ✅ pass |
| Forged/invalid token rejection | expired/wrong-audience/wrong-signature tests | ✅ pass |
| Ownership enforcement (service) | workspace/source/memory fakes | ✅ pass |
| Fabricated evidence ids stripped | generation tests | ✅ pass |
| Unresolvable/foreign evidence rejected pre-model | verification tests | ✅ pass |
| Prompt injection: system/evidence separation | structural tests | ✅ pass |
| Prompt injection: injected ids cannot enter answers | structural tests | ✅ pass |
| Verification failure ≠ support | tests | ✅ pass |
| Filename traversal sanitization | tests | ✅ pass |
| MIME sniffing vs declared type | tests | ✅ pass |
| Malformed/corrupt/empty document rejection | extraction tests | ✅ pass |
| Status transition restrictions | memory tests | ✅ pass |
| Conflict resolution user-only | memory tests | ✅ pass |
| Git secret exclusion | .gitignore + check-ignore | ✅ pass |

## Written, pending Supabase stack (integration suite, skips honestly)

- Cross-user RLS isolation: source/chunk/embedding/conversation (user B sees
  nothing of user A; anonymous denied).
- Retrieval function scoping (SECURITY INVOKER): foreign workspace returns [].
- Storage privacy: anonymous download denied; foreign object denied; private
  bucket; owner signed URLs.
- Unauthorized correction/delete cross-user → NotFound.
- Full lifecycle E2E with real data flows.

## Prompt-injection posture (structural, not probabilistic)

- System instructions are separate from evidence; evidence labelled untrusted.
- Models cannot introduce evidence ids (server-enforced supplied set).
- Models cannot execute SQL/shell/filesystem — agents call validated services.
- Verification resolves evidence from the DB, never from model text.
- Live model behaviour under injection is measured in evaluation, not assumed.

## Known limitations

- No rate limiting implemented yet (documented strategy in SECURITY.md §9).
- No secret-scanning CI step yet (planned; .gitignore verified manually).
- RLS policies not yet executed against a live database.
- Single-user prototype; no audit certification, no regulated-data handling.

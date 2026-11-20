# THREAT_MODEL.md — MNEMOS Proportionate Threat Model (Phase 6B)

Scope: single-user/few-user prototype on Supabase + OpenRouter. Not an
enterprise certification. Each threat lists impact, mitigation, test evidence
and residual risk. "Tested" = offline unit/API test; "Integration" = written,
runs only with a live Supabase stack (currently BLOCKED on credentials).

| # | Threat | Impact | Mitigation | Evidence | Residual risk |
|---|---|---|---|---|---|
| T1 | Account compromise | Access to a user's corpus | Supabase Auth (password ≥8 letters+digits), JWT verification server-side, session expiry handling | Tested (token verifier, auth boundary) | Phishing/credential reuse outside app control |
| T2 | Cross-user data leakage | Private knowledge exposed | RLS deny-by-default on every table; ownership via workspace chain; service-level checks; NotFound for foreign ids | Tested (service) + Integration (RLS suite, blocked) | RLS not yet executed on live DB |
| T3 | Forged identity | Acting as another user | Identity ONLY from verified JWT `sub`; frontend ids never trusted | Tested | — |
| T4 | Malicious upload | Parser exploit / storage abuse | MIME sniffing, size cap 20 MiB, filename sanitization, no execution, private bucket | Tested (extraction/sniffing) | Zero-day parser bugs (pypdf/python-docx) |
| T5 | Prompt injection via documents | Model misled, fake citations | System/evidence separation; evidence ids server-enforced; verification resolves DB passages; no tool exec from content | Tested (structural injection tests) | Model may still be semantically misled; not "solved" |
| T6 | Malicious model output | Fabricated evidence/claims | Schema validation; fabricated ids stripped; unresolvable refs rejected pre-verification | Tested | Model can produce plausible-but-wrong text (marked unverified) |
| T7 | Unauthorized memory write | History tampering | Owner-only corrections; restricted transitions; superseded terminal; no agent SQL | Tested (memory service) | — |
| T8 | Credential exposure | Full DB/provider access | Secrets server-side only; SecretStr masking; .gitignore; CI secret-scan; anon key only in browser | Tested + CI scan | Operator misconfiguration |
| T9 | Storage misconfiguration | Public document access | Private bucket; owner-scoped path policies; signed URLs; no public reads | Integration (blocked) | Policies unverified on live project |
| T10 | API abuse / cost runaway | Excessive model spend | Sliding-window rate limit on /ask + /upload (config); bounded retries; usage recording | Tested (rate limiter) | In-process limit resets on restart; single-instance only |
| T11 | Excessive verification cost | Unnecessary spend | One verification call per answer; no re-verification loops; usage visible in Memory page | Design + usage API | — |
| T12 | Session fixation/expiry | Stale authorized state | supabase-js refresh; 401 handler drops session → sign-in | Implemented | — |
| T13 | Data loss on correction | History erased | Corrections append versions; old preserved + linked; no delete path for chunks/versions | Tested | Source deletion is explicit owner action (cascades) |
| T14 | Provider outage | Failed answers | Typed errors; honest failure status; no fabricated success | Tested (adapter fault injection) | External availability not guaranteed |

## Explicit non-goals
- No claim of prompt-injection immunity (T5 residual).
- No enterprise audit/SSO/compliance certification.
- No protection against a compromised Supabase project itself (trust boundary).

## Verification status
Offline controls are unit/API tested (206 backend tests). Database-level RLS,
storage privacy and live provider behaviour are integration-tested but
BLOCKED until Supabase/OpenRouter credentials are provided (see COMPLETION_AUDIT.md §5).

# docs/SECURITY.md — Security Baseline

Honest posture (blueprint §12.1): proportionate prototype security, enforced server-side.
**No claim of enterprise-grade security or certification.** This baseline is binding from
Phase 0; each phase verifies its relevant controls.

## 1. Secret management

- Secrets only in environment variables (`.env`, git-ignored) or platform secret stores.
- `.env.example` files contain explicitly-labelled placeholders only.
- Backend uses Pydantic `SecretStr`: masked in repr/dumps (tested).
- `SUPABASE_SERVICE_KEY` and `OPENROUTER_API_KEY` are server-side only; never in frontend
  code, `VITE_` variables, bundles, logs, traces, error payloads or API responses.
- CI secret hygiene: `.gitignore` covers `.env*` (except examples); a secret-scan step is
  planned for CI before Phase 1 (tracked in TRACKER.md); never paste keys into issues/commits.
- If a secret is ever exposed: rotate immediately at the provider, then purge history
  (owner decision — never force-push without approval).

## 2. Authentication and authorization boundaries

- Identity: Supabase Auth (Phase 1). Backend verifies the JWT on every authenticated route.
- Authorization is **server-side**: RLS policies (deny by default) + service-level ownership
  checks. Frontend checks are UX only.
- Every user-owned row resolves to an owner via the workspace chain; forged workspace ids
  must return nothing and leak no existence information (FR-003; 404 not 403 for foreign ids).
- Privileged service-role operations: minimal, server-side, reviewed; never the default
  path for user requests.

## 3. Input validation

- All API bodies validated (Pydantic): types, bounds, lengths, enums; reject rather than
  silently clamp semantic limits.
- Uploads (Phase 1): size limit before processing; declared AND sniffed MIME type; filename
  sanitization (no path traversal); reject empty extraction; never execute uploaded content;
  store originals in private buckets under user-scoped paths.
- Model outputs are untrusted input: schema-validated; evidence refs must resolve to
  supplied passages (FR-034/061).
- SQL: parameterized only; no string-built SQL; no agent-generated SQL, ever.

## 4. Supabase RLS planning

See `docs/SUPABASE.md` §4 for the policy model and per-migration checklist. Key points:
RLS enabled in the creating migration; per-operation policies; ownership via
`workspace.owner_id = auth.uid()`; no DELETE policies on history-bearing tables; negative
cross-workspace tests required.

## 5. Secure logging and data minimization

- Never log: secrets, tokens, full document text, full prompts containing user content.
- Log: request ids, step names, model ids, settings, usage, durations, outcome codes.
- Traces store references (ids/offsets), not copies of passages, wherever reconstruction
  allows (NFR-010); where text is required for replay, retention is reviewed field by field.
- Error messages to clients: stable code + safe message; no stack traces, SQL, internal
  paths or provider internals.

## 6. Transport and CORS

- HTTPS for all external calls (Supabase, OpenRouter). Local dev may use http on localhost.
- CORS: explicit configured frontend origin; credentials allowed only for that origin;
  never `*` (tested).

## 7. Dependency and supply-chain hygiene

- Lockfiles committed (`uv.lock`, `package-lock.json`); CI installs from locks.
- Minimal dependency surface; each addition justified (RULES §3).
- Periodic `npm audit` and Python advisory review before evaluation/release; findings
  recorded in TRACKER.md. No automatic major upgrades.

## 8. Prompt-injection posture (future document/agent workflows)

- Retrieved passages, uploaded documents and model outputs are **data, never instructions**.
- System prompts are constructed only by application code; document text is delimited and
  labelled as untrusted content in prompts.
- Agents have no capability to execute instructions found in content: their tool surface
  is a fixed, validated set of service operations (no shell, no arbitrary SQL, no URL fetch).
- Verification treats "the document says to ignore rules" as content to judge, not obey.
- Claim/evidence schemas constrain what a model can cause the system to do (FR-031..034).

## 9. API rate limiting strategy

- Phase 1+: per-user/IP limits on expensive endpoints (question asking, upload) at the
  application layer; Supabase platform limits backstop auth endpoints.
- OpenRouter 429s handled by bounded backoff (ADR-004), never by infinite retry.
- Limits are configuration; values fixed by measurement, recorded as a decision.

## 10. Privacy

- Test/evaluation corpora: synthetic, public or permissioned only (NFR-009).
- External transfer disclosure: when a model is called, required passages leave the system
  via OpenRouter — stated plainly to the user (proposal §3.6).
- Local embeddings avoid sending the whole corpus to any provider.
- No third-party personal data; no analytics/telemetry beyond operational traces.

## 11. Verification schedule

| Control | Verified when |
|---|---|
| Secret masking, placeholder handling, CORS, no-secret health payloads | Phase 0 ✅ (tests) |
| Git secret exclusion | Phase 0 ✅ (check-ignore at checkpoint) |
| RLS negative tests, JWT verification, upload validation | Phase 1 gate |
| Model-output validation, fault injection, log minimization | Phase 3 gate |
| Full secret scan + dependency audit | before Phase 5 evaluation |

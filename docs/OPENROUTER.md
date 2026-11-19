# docs/OPENROUTER.md — OpenRouter Integration Strategy

Decision: [ADR-004](adr/ADR-004-openrouter-adapter.md). **Phase 0 status: configuration and
documentation only. No adapter implementation. No paid model calls.**

## 1. What OpenRouter is (and is not)

OpenRouter is an API gateway exposing many language models through one OpenAI-compatible
interface. It is **not a model**. Inference runs at the underlying provider; OpenRouter
normalizes formats and routes by model identifier. Consequences:

- Changing `OPENROUTER_MODEL_*` changes the serving model with no code change (FR-065).
- Capabilities (structured output, tool calling, context length, pricing, rate limits)
  **vary per model** and must be checked per candidate — never assumed.
- Hosted model behaviour can drift; the exact model id is recorded with every run (NFR-007).

## 2. Configuration (implemented in Phase 0)

| Variable | Purpose | Default |
|---|---|---|
| `OPENROUTER_API_KEY` | server-side secret (`SecretStr`) | empty/placeholder ⇒ not configured |
| `OPENROUTER_BASE_URL` | API base | `https://openrouter.ai/api/v1` |
| `OPENROUTER_MODEL_DEFAULT` | default model id | **empty** (TD-11 deferred) |
| `OPENROUTER_MODEL_RETRIEVAL` | optional retrieval-specialist override | empty ⇒ falls back to default |
| `OPENROUTER_MODEL_MEMORY` | optional memory-specialist override | empty ⇒ default |
| `OPENROUTER_MODEL_VERIFICATION` | optional verification-specialist override | empty ⇒ default |
| `OPENROUTER_TIMEOUT_SECONDS` | per-call timeout | 60 |
| `OPENROUTER_MAX_RETRIES` | bounded retry count | 3 |

Validation behaviour (tested): placeholders never count as configured; secrets masked in
repr/dumps; invalid timeouts/retries rejected at startup. If no model is configured, the
future adapter must raise a typed `ModelNotConfigured` error — never silently pick a model.

## 3. Adapter design (Phase 3 specification)

Location: `backend/src/mnemos/integrations/openrouter/`. The **only** model code path.

- **Request normalization**: internal typed request (messages, settings, response schema)
  → OpenAI-compatible chat-completions payload; optional OpenRouter headers
  (`HTTP-Referer`, `X-Title`) for attribution.
- **Response normalization**: provider response → internal typed result (content, parsed
  structured output, usage, model id actually served).
- **Structured output**: request JSON-schema/JSON-mode where the candidate supports it;
  validate against the Pydantic contract regardless (FR-061). Malformed output ⇒ bounded
  repair retry, then typed `InvalidModelOutput`.
- **Timeouts**: per-call `OPENROUTER_TIMEOUT_SECONDS`; expiry ⇒ `ModelTimeout`.
- **Retries**: ≤ `OPENROUTER_MAX_RETRIES`, exponential backoff + jitter; retry only
  timeouts/429/transient 5xx; honour `Retry-After` when present. Never retry auth/4xx
  request errors.
- **Error classes**: `ModelNotConfigured`, `ModelTimeout`, `RateLimited`, `ProviderError`,
  `InvalidModelOutput`, `ModelUnavailable` (FR-067). Each maps to a stated user-facing
  outcome (NFR-006).
- **Usage logging**: model id, settings, timestamp, prompt/completion tokens, cost when
  reported (FR-062, NFR-003). Prompts containing document text are NOT logged (NFR-010).
- **Tool calling**: only if a candidate's compatibility is verified; agent control flow
  stays deterministic regardless (blueprint §0.3.5) — tools are data operations, not
  routing decisions.

## 4. Model selection procedure (TD-11, deferred)

1. Shortlist candidates by: availability, context length ≥ corpus needs, structured-output
   support, tool-calling support where required, price, rate limits, data-handling terms.
2. Feasibility checks on a small synthetic set (owner approval required for any paid call).
3. Select one model for **both** MNEMOS and the baseline (fair comparison, blueprint §10.1).
4. Record ids, settings, prices and dates in DECISIONS.md and with every evaluation run.

## 5. Security and privacy

- Key lives only in server env; never in frontend, `VITE_` vars, logs, traces, responses.
- Only the passages a request requires are sent to the provider; this external transfer is
  disclosed to the user (proposal §3.3, blueprint §12.1).
- Review OpenRouter + underlying provider data-handling terms at selection time; record.
- Treat all model output as untrusted data (prompt-injection posture, SECURITY.md §8).

## 6. Testing strategy (Phase 3)

- Mocked httpx transport: success, timeout, 429 with Retry-After, 5xx, malformed JSON,
  schema-invalid output, unknown model. No network, no cost, deterministic.
- Fault-injection tests prove each typed error and the bounded retry behaviour (FR-066/067).
- One optional live connectivity smoke test, explicitly owner-approved, excluded from CI.

## 7. Owner manual steps

1. Create an account at https://openrouter.ai and generate an API key.
2. Set a spending limit appropriate for a student project.
3. Put the key in `.env` (`OPENROUTER_API_KEY`). Leave model ids empty until selection.
4. Approve (or decline) any paid connectivity test explicitly.

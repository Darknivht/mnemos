# ADR-004 — OpenRouter integration: single adapter, configuration-driven models

- **Date:** 2026-11-19
- **Status:** Accepted

## Context

TD-05 (SPECIFIED): model inference goes through OpenRouter, a routing/model-access layer —
not a model. The proposal forbids hardcoding the application to one model and requires
server-side key handling, usage logging and explicit failure states (FR-064..067). Model
selection itself is DEFERRED (TD-11) so the baseline comparison stays fair.

## Decision

1. **One adapter module** (`backend/src/mnemos/integrations/openrouter/`, Phase 3) is the
   only code path that calls any model. Everything else is deterministic and testable
   without network access.
2. **Configuration, not constants** (FR-065): `OPENROUTER_MODEL_DEFAULT` plus optional
   per-responsibility overrides (`_RETRIEVAL`, `_MEMORY`, `_VERIFICATION`). All empty until
   feasibility checks select candidates. Empty default = adapter refuses to call, with a
   typed "model not configured" error — never a silent fallback model.
3. **Server-side secret** (FR-064): `OPENROUTER_API_KEY` read from env via `SecretStr`;
   never logged, never in responses, never in frontend code or `VITE_` variables.
4. **Transport policy**: httpx client; per-call timeout (`OPENROUTER_TIMEOUT_SECONDS`,
   default 60s); bounded retries (`OPENROUTER_MAX_RETRIES`, default 3) with exponential
   backoff + jitter, retryable classes only (timeouts, 429, transient 5xx). Non-retryable:
   auth errors, invalid request, schema-invalid output after bounded repair attempts.
5. **Typed errors** (FR-067): `ModelTimeout`, `RateLimited`, `ProviderError`,
   `InvalidModelOutput`, `ModelNotConfigured`, `ModelUnavailable`.
6. **Normalization + validation**: OpenAI-compatible chat-completions request/response
   shapes normalized internally; structured outputs validated against Pydantic contract
   models (FR-061). Capability checks (JSON mode, tool calling, context length) are part of
   candidate selection, never assumed uniform across models.
7. **Execution records** (FR-062, NFR-003/007): every call logs exact model id, settings,
   timestamp, token usage and cost where the API reports it.
8. **Embeddings are excluded**: they run locally (TD-03) for cost, privacy and
   reproducibility; OpenRouter is for generation/verification calls only.
9. **Phase 0 boundary**: configuration + documentation only. No adapter implementation,
   no paid calls. Any connectivity test requires explicit owner approval.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Direct provider SDKs (OpenAI/Anthropic/etc.) | Locks application to providers; defeats TD-05 and the model-comparison requirement |
| LangChain/LiteLLM abstraction layer | Extra dependency surface and leaky abstractions; the adapter is small enough to own; revisit only if tool-calling complexity proves it necessary (recorded as future decision) |
| OpenRouter for embeddings too | Per-call cost, network dependency and model-drift risk for the retrieval index; local embeddings are reproducible |
| Hardcoded sensible default model | Violates FR-065 and TD-11; would bias the evaluation |

## Consequences

- Model switching is a config change; evaluation can compare candidates fairly.
- The adapter is a natural fault-injection point (R-04, R-08 mitigations).
- Risk: OpenRouter pricing/availability/terms change — checked at candidate selection and
  recorded per run (proposal §1.8).
- Risk: structured-output support varies by model — capability gate before selection.

**Replaceability:** the adapter interface is provider-agnostic; swapping the gateway means
rewriting one module.

## Verification

Phase 0: env schema + placeholder handling + secret masking tested (backend tests); strategy
documented in `docs/OPENROUTER.md`. Adapter behaviour tests arrive with Phase 3.

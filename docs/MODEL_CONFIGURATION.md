# MODEL_CONFIGURATION.md — MNEMOS (Phase 6C)

## Principle
The model-access layer is a routing gateway, NOT a model. No model id is
hardcoded. Selection is configuration; capabilities are verified per model.

## Provider selection (ADR-015)
`LLM_PROVIDER=openrouter|google` (default `openrouter`, the approved primary).
Both providers expose OpenAI-compatible chat-completions APIs; one adapter
resolves endpoint/key/model from the active provider. Business logic is
provider-agnostic.

| Provider | Endpoint | Key source | Notes |
|---|---|---|---|
| OpenRouter (primary) | `https://openrouter.ai/api/v1` | openrouter.ai/keys | Approved in the proposal; many models |
| Google AI Studio | `https://generativelanguage.googleapis.com/v1beta/openai` | aistudio.google.com/apikey | Free tier; reliable JSON schema; **free-tier inputs may be used for training** |

**Privacy:** on Google's free tier, use synthetic/public corpora only, or
disclose to users that content may be used for training. The evaluation corpus
is synthetic. Paid tiers / OpenRouter avoid this depending on provider terms.

## Server-side variables (never in frontend)
| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | Server-side secret |
| `OPENROUTER_BASE_URL` | Default `https://openrouter.ai/api/v1` |
| `OPENROUTER_MODEL_DEFAULT` | Default generation model (empty until selected) |
| `OPENROUTER_MODEL_RETRIEVAL/MEMORY/VERIFICATION` | Optional per-specialist overrides |
| `OPENROUTER_TIMEOUT_SECONDS` | Per-call timeout (default 60) |
| `OPENROUTER_MAX_RETRIES` | Bounded retries (default 3) |

## Selection procedure (TD-11)
1. Shortlist candidates by availability, context length, structured-output
   support, price, rate limits, data-handling terms.
2. Verify capabilities with a small approved test (paid calls need owner approval).
3. Choose ONE model for both MNEMOS and the baseline (fair comparison).
4. Record id + settings + date in DECISIONS.md and with every evaluation run.

## Capability checks (do not assume uniformity)
- Structured output (JSON schema) — required for claim/verification schemas.
- Context length — must fit question + retrieved passages.
- Tool calling — only if a verified candidate supports it; control flow stays
  deterministic regardless.
- If a model lacks structured output, schema validation rejects malformed
  output as `invalid_model_output` (never silently accepted).

## Embeddings are separate
Local `sentence-transformers/all-MiniLM-L6-v2` (384-d) executed by ONNX Runtime via
`fastembed` (ADR-016). NOT OpenRouter (its API is chat-completions; no compatible
embeddings endpoint for this model). Changing the embedding model requires a new
migration (dimensions) + explicit reindex; vectors from different models are never
mixed (model-scoped search).

## Failure behaviour
- No model configured → `model_not_configured` (no silent fallback).
- Timeout/rate-limit/provider error → typed errors, bounded retries.
- Unsupported model → `model_unavailable`.
- Usage (tokens) recorded per call; cost computed externally from pricing.

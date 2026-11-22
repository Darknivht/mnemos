# ADR-015 — Configurable model provider: OpenRouter (primary) + Google AI Studio

- **Date:** 2026-11-22
- **Status:** Accepted

## Context

The approved proposal names OpenRouter as the model-access layer (objective 6).
Live evaluation (EVALUATION_RESULTS.md) showed the only OpenRouter model available
on the owner's free tier (`baidu/ernie-5.5-flash-preview:free`) rate-limits
aggressively and emits schema-invalid structured output, preventing a fair
MNEMOS-vs-RAG comparison. The owner chose to add Google AI Studio (generous free
tier, reliable JSON-schema output via its OpenAI-compatible endpoint).

## Decision

1. **Provider is configuration**: `LLM_PROVIDER=openrouter|google` (default
   `openrouter`). The adapter (`integrations/openrouter.py`) resolves endpoint,
   key and model ids from the active provider's settings. Both providers speak
   the OpenAI-compatible chat-completions protocol, so transport, retries,
   error typing, usage parsing and schema enforcement are shared unchanged.
2. **OpenRouter remains the approved primary integration** — fully implemented,
   tested and retained. Google is an additional verified provider, not a
   replacement of the research architecture.
3. **Per-provider model ids** (`GOOGLE_MODEL_*`, `OPENROUTER_MODEL_*`); no model
   id in code (FR-065 preserved). Empty model ⇒ typed `ModelNotConfigured`.
4. **Evaluation fairness rule unchanged**: both systems use the SAME provider
   and model in a run; the report records provider + model id.
5. **Privacy disclosure**: Google's free tier may use inputs for training.
   The evaluation corpus is synthetic; personal corpora on the free tier must
   be disclosed to users (docs/MODEL_CONFIGURATION.md, USER_GUIDE). Paid tier
   or OpenRouter avoids this.

## Academic scope note (for supervisor review)

Objective 6 says "through OpenRouter". The OpenRouter integration is implemented
and live-verified; the evaluation may additionally run via Google AI Studio
because the free-tier OpenRouter model could not reliably support structured
outputs. This divergence is recorded here and must be stated in the final
report; supervisor approval should be confirmed.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Pay for a better OpenRouter model | Valid (zero code); owner preferred $0 via Google free tier |
| Replace OpenRouter entirely | Would silently change the approved research scope |
| Separate Google adapter class | Duplicate protocol code; both endpoints are OpenAI-compatible — one adapter with provider config is simpler |
| Groq / OpenAI direct | Equivalent approach; Google chosen for free tier + schema reliability |

## Consequences

- 9 new provider-selection tests (endpoint/key/model resolution, typed errors,
  OpenRouter path unchanged); offline suite 215 passing.
- `/ready` reports the active provider; `/health` reports provider-agnostic
  `model` configuration status.
- Live Google verification + re-run evaluation pending the owner's API key.

"""Live smoke test: one real Google AI Studio call through the adapter.

Verifies: authentication, chat completion, structured output (JSON schema),
usage recording. One generation call + one schema call — minimal cost (free tier).
"""

import json

from mnemos.config import Settings
from mnemos.contracts.generation import GENERATION_SCHEMA
from mnemos.integrations.openrouter import OpenRouterAdapter

settings = Settings()
print("provider:", settings.llm_provider)
print("model:", settings.llm_model_default)
print("configured:", settings.llm_configured)

adapter = OpenRouterAdapter(settings)

# 1) Plain call.
result = adapter.chat(
    [
        {"role": "system", "content": "Reply with exactly: MNEMOS OK"},
        {"role": "user", "content": "ping"},
    ]
)
print("plain content:", result.content[:80])
print("served model:", result.model_id)
print("usage:", result.usage.__dict__)
print("duration_ms:", result.duration_ms)

# 2) Structured-output call with the real generation schema.
structured = adapter.chat(
    [
        {
            "role": "system",
            "content": (
                "Produce JSON matching the schema. The evidence says the deadline "
                "is Friday. Cite evidence id ev1."
            ),
        },
        {
            "role": "user",
            "content": (
                "Question: when is the deadline? Evidence: [evidence_id=ev1] "
                "The deadline is Friday."
            ),
        },
    ],
    json_schema=GENERATION_SCHEMA,
)
print("structured content:", structured.content[:300])

parsed = json.loads(structured.content)
print("schema keys:", sorted(parsed.keys()))
print("claims:", parsed.get("claims"))

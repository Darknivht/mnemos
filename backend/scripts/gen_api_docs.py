"""Generate API_DOCUMENTATION.md from the live OpenAPI schema (Stage 6)."""

from pathlib import Path

from mnemos.config import Settings
from mnemos.main import create_app

app = create_app(Settings(_env_file=None))
spec = app.openapi()
lines = [
    "# API_DOCUMENTATION.md — MNEMOS (generated from OpenAPI)",
    "",
    "Base path: `/api/v1`. Auth: Supabase Bearer JWT (server-verified).",
    "Errors: common envelope `{error:{code,message,request_id,details?}}`.",
    "",
    "| Method | Path | Summary |",
    "|---|---|---|",
]
for path, methods in sorted(spec["paths"].items()):
    for method, op in methods.items():
        if method in ("get", "post", "put", "patch", "delete"):
            lines.append(f"| {method.upper()} | `{path}` | {op.get('summary', '')} |")
lines += [
    "",
    "## Auth",
    "All product endpoints require `Authorization: Bearer <supabase_access_token>`.",
    "`/health`, `/ready`, `/api/v1/meta` are public.",
    "",
    "## Rate limits",
    "`/ask` and `/sources/upload` are rate-limited per identity (default 20/min,",
    "config `EXPENSIVE_RATE_LIMIT_PER_MINUTE`). Exceeding returns 429 + Retry-After.",
    "",
    "## Notes",
    "- Ask supports mode=orchestrated|direct (+agent_id) and baseline=true (conventional RAG).",
    "- Retrieval returns stable evidence references; scores are ranking signals only.",
    "- Traces (/interactions/{id}) expose real persisted execution steps.",
    "- Usage (/workspaces/{id}/usage) reports measured tokens; cost is not invented.",
]
out = Path(__file__).resolve().parents[2] / "docs" / "API_DOCUMENTATION.md"
out.write_text("\n".join(lines), encoding="utf-8")
print("paths:", len(spec["paths"]), "->", out)

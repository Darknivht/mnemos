# API_DOCUMENTATION.md — MNEMOS (generated from OpenAPI)

Base path: `/api/v1`. Auth: Supabase Bearer JWT (server-verified).
Errors: common envelope `{error:{code,message,request_id,details?}}`.

| Method | Path | Summary |
|---|---|---|
| POST | `/api/v1/chunks/{chunk_id}/correction` | Correct Chunk |
| GET | `/api/v1/chunks/{chunk_id}/history` | Chunk History |
| POST | `/api/v1/chunks/{chunk_id}/status` | Set Status |
| POST | `/api/v1/conflicts/{conflict_id}/resolution` | Resolve Conflict |
| GET | `/api/v1/interactions/{interaction_id}` | Get Trace |
| GET | `/api/v1/me` | Me |
| GET | `/api/v1/meta` | Meta |
| GET | `/api/v1/sources/{source_id}` | Get Source |
| DELETE | `/api/v1/sources/{source_id}` | Delete Source |
| GET | `/api/v1/workspaces` | List Workspaces |
| POST | `/api/v1/workspaces` | Create Workspace |
| GET | `/api/v1/workspaces/{workspace_id}` | Get Workspace |
| PATCH | `/api/v1/workspaces/{workspace_id}` | Update Workspace |
| DELETE | `/api/v1/workspaces/{workspace_id}` | Delete Workspace |
| POST | `/api/v1/workspaces/{workspace_id}/ask` | Ask |
| GET | `/api/v1/workspaces/{workspace_id}/conflicts` | List Conflicts |
| GET | `/api/v1/workspaces/{workspace_id}/conversations` | List Conversations |
| POST | `/api/v1/workspaces/{workspace_id}/conversations` | Create Conversation |
| GET | `/api/v1/workspaces/{workspace_id}/conversations/{conversation_id}` | Get Conversation |
| DELETE | `/api/v1/workspaces/{workspace_id}/conversations/{conversation_id}` | Delete Conversation |
| GET | `/api/v1/workspaces/{workspace_id}/memory` | List Memory |
| POST | `/api/v1/workspaces/{workspace_id}/retrieve` | Retrieve |
| GET | `/api/v1/workspaces/{workspace_id}/sources` | List Sources |
| POST | `/api/v1/workspaces/{workspace_id}/sources/notes` | Create Note |
| POST | `/api/v1/workspaces/{workspace_id}/sources/upload` | Upload Document |
| GET | `/api/v1/workspaces/{workspace_id}/usage` | Usage Summary |
| GET | `/health` | Health |
| GET | `/ready` | Ready |

## Auth
All product endpoints require `Authorization: Bearer <supabase_access_token>`.
`/health`, `/ready`, `/api/v1/meta` are public.

## Rate limits
`/ask` and `/sources/upload` are rate-limited per identity (default 20/min,
config `EXPENSIVE_RATE_LIMIT_PER_MINUTE`). Exceeding returns 429 + Retry-After.

## Notes
- Ask supports mode=orchestrated|direct (+agent_id) and baseline=true (conventional RAG).
- Retrieval returns stable evidence references; scores are ranking signals only.
- Traces (/interactions/{id}) expose real persisted execution steps.
- Usage (/workspaces/{id}/usage) reports measured tokens; cost is not invented.
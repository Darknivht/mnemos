# TROUBLESHOOTING.md — MNEMOS (Phase 6C)

| Symptom | Likely cause | Action |
|---|---|---|
| `/ready` returns `ready:false` | Supabase not configured | Set `SUPABASE_URL` + `SUPABASE_ANON_KEY` in backend env; restart |
| Sign-in page says "not configured" | Frontend lacks public Supabase values | Set `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY`; rebuild frontend |
| 401 on every API call | Missing/expired JWT or wrong `SUPABASE_JWT_SECRET` | Re-sign-in; verify JWT secret matches project (or use JWKS) |
| Ask returns `model_not_configured` | No `OPENROUTER_MODEL_DEFAULT` | Select a model (capability-checked) and set it server-side |
| Ask returns `rate_limited` (429) | Too many requests | Wait `Retry-After`; raise `EXPENSIVE_RATE_LIMIT_PER_MINUTE` if justified |
| Upload rejected "does not match declared type" | MIME sniff mismatch | Upload a genuine file of the supported type |
| PDF rejected "no extractable text" | Scanned/image PDF | OCR not implemented; use a text-based PDF |
| Source stuck `failed` | Extraction/embedding error | Read `processing_error`; re-upload corrected file (idempotent by hash) |
| Answer `unverified` | Verification call failed | Check OpenRouter connectivity/quota; retry; never treated as supported |
| Answer `insufficient_evidence` | Nothing met relevance floor | Add relevant knowledge; or use retrieval inspector to debug ranking |
| Empty retrieval for known fact | Exact identifier vs semantic | Lexical signal handles ids; check query wording; inspect via /retrieve |
| Frontend can't reach backend | Wrong `VITE_API_BASE_PATH` / CORS | Use same-origin reverse proxy (nginx) or set correct base + `FRONTEND_URL` |
| 3D hero blank | WebGL unavailable / reduced motion | Static SVG fallback renders automatically |

## Diagnostic commands (tested)
```bash
cd backend && uv run pytest -q          # offline suite
cd backend && uv run mypy               # types
cd frontend && npm run test             # component suite
curl -s localhost:8000/health           # liveness
curl -s localhost:8000/ready            # readiness
```

## Live integration checks (require credentials — currently BLOCKED)
```bash
cd backend && uv run pytest -m integration   # RLS/storage/E2E against real stack
uv run python -m mnemos.evaluation.runner    # full MNEMOS vs RAG evaluation
```

# KNOWN_ISSUES.md — MNEMOS (Phase 7)

Classified per QA severity. P0/P1 must be resolved before release; none are
open in the offline-verified scope. Items blocked on credentials are labelled.

## Open — blocked on external credentials (not code defects)
| ID | Severity | Issue | Unblock action |
|---|---|---|---|
| K1 | P1 (verification) | Live Supabase RLS/storage/pgvector never executed | Provide Supabase project; run `pytest -m integration` |
| K2 | P1 (verification) | Live OpenRouter inference never executed | Provide API key + model; run evaluation runner |
| K3 | P2 | Full MNEMOS-vs-RAG empirical results absent | K1+K2, then `python -m mnemos.evaluation.runner` |
| K4 | P2 | Production deployment not performed | Deploy via Dockerfiles/compose; run PRODUCTION_ENVIRONMENT checklist |

## Open — accepted prototype limitations (P3, documented)
| ID | Issue | Rationale / mitigation |
|---|---|---|
| K5 | Rate limiter is in-process (resets on restart; single instance) | Proportionate to single-process NFR-008; documented in THREAT_MODEL T10 |
| K6 | Offline retrieval lexical signal approximates FTS | Documented deviation; live-DB eval is the authoritative measure (K1) |
| K7 | Small evaluation dataset (8 eval cases) | Conclusions must be scoped; per-case reporting; no broad generalization |
| K8 | No OCR for scanned PDFs | Explicitly rejected with honest message; out of approved scope |
| K9 | Streaming not implemented | Deliberate (disproportionate complexity); asks are synchronous with honest status |
| K10 | Direct-specialist mode shares the orchestrated pipeline scoped to the specialist | Specialist-specific dialogue policies are a documented refinement |
| K11 | Prompt injection not "solved" | Structural defences tested; semantic residual risk acknowledged (T5) |
| K12 | supabase-py/starlette upstream deprecation warnings | Tracked; harmless; revisit on dependency bump |

## Resolved this milestone
- Stale "Phase 3 disabled" composer messaging removed (G13).
- Missing memory/retrieval/trace/usage UI + APIs implemented (G1–G4, G8–G10).
- No rate limiting → sliding-window limiter added (G5).
- No readiness endpoint → /ready added (G4).
- No password recovery / 401 handling → implemented (G14).
- No onboarding / notifications → implemented (G11, G12).

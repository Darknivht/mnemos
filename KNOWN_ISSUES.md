# KNOWN_ISSUES.md — MNEMOS (updated 2026-11-23, final report milestone)

Classified per QA severity. P0/P1 must be resolved before release; none are open.

## Resolved — formerly blocked on external credentials
| ID | Issue | Resolution (evidence) |
|---|---|---|
| K1 | Live Supabase RLS/storage/pgvector never executed | RESOLVED 2026-11-22: 24/24 integration tests pass against hosted project (TRACKER.md); two real schema defects found and fixed via reviewed migrations |
| K2 | Live model inference never executed | RESOLVED 2026-11-22/23: three live evaluation runs; authoritative run 3 via Google AI Studio `gemini-3.1-flash-lite` (ADR-015; OpenRouter path implemented and tested, free-tier model schema-incapable) |
| K3 | Full MNEMOS-vs-RAG empirical results absent | RESOLVED: `evaluation_report_final.json` (run 3, corrected usage accounting); interpreted in EVALUATION_RESULTS.md with honest negatives |

## Open
| ID | Severity | Issue | Unblock action |
|---|---|---|---|
| K4 | P2 | Production deployment not performed (configs ready: Dockerfiles, compose, nginx, CI) | Deploy and run PRODUCTION_ENVIRONMENT checklist |
| K13 | P1 (user action) | Google API key rotation pending — an earlier key appeared in local request logs before the redaction fix (`bc7058f`) | User rotates the key in Google AI Studio and updates `.env` |

## Open — accepted prototype limitations (P3, documented)
| ID | Issue | Rationale / mitigation |
|---|---|---|
| K5 | Rate limiter is in-process (resets on restart; single instance) | Proportionate to single-process NFR-008; documented in THREAT_MODEL T10 |
| K6 | Offline retrieval lexical signal approximates FTS | Documented deviation; live-DB evaluation (run 3) is the authoritative measure |
| K7 | Small evaluation dataset (8 eval cases) | Conclusions must be scoped; per-case reporting; no broad generalization |
| K8 | No OCR for scanned PDFs | Explicitly rejected with honest message; out of approved scope |
| K9 | Streaming not implemented | Deliberate (disproportionate complexity); asks are synchronous with honest status |
| K10 | Direct-specialist mode shares the orchestrated pipeline scoped to the specialist | Specialist-specific dialogue policies are a documented refinement |
| K11 | Prompt injection not "solved" | Structural defences tested; semantic residual risk acknowledged (T5) |
| K12 | supabase-py/starlette upstream deprecation warnings | Tracked; harmless; revisit on dependency bump |
| K14 | Free-tier Google provider may use inputs for training | Disclosed (ADR-015); evaluation corpus synthetic; real personal data requires paid tier or different provider |
| K15 | Verification is model-based, best-effort | Not a correctness guarantee; failures explicit (FR-042); false abstention observed and reported (direct-01) |

## Resolved this milestone
- Stale "Phase 3 disabled" composer messaging removed (G13).
- Missing memory/retrieval/trace/usage UI + APIs implemented (G1–G4, G8–G10).
- No rate limiting → sliding-window limiter added (G5).
- No readiness endpoint → /ready added (G4).
- No password recovery / 401 handling → implemented (G14).
- No onboarding / notifications → implemented (G11, G12).

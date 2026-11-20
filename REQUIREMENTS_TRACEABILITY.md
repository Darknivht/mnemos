# REQUIREMENTS_TRACEABILITY.md — MNEMOS (Phase 7A)

Objective → implementation → test → verification level. Levels:
**V**=verified offline (unit/API/component), **I**=integration written but
BLOCKED on credentials, **B**=blocked (needs live provider/DB).

## Research objectives (proposal §1.4)

| Obj | Objective | Implementation | Tests | Level |
|---|---|---|---|---|
| O1 | Literature review | Academic (out of software scope) | — | n/a |
| O2 | Specify requirements | REQUIREMENTS.md, blueprint §2–3 | traceability doc | V |
| O3 | Provenance & revision model | knowledge_schema migration; contracts/knowledge.py; memory_service | test_memory_service, test_chunking, integration RLS | V + I(B) |
| O4 | Ingestion + evidence-linked retrieval + responses | ingestion_service, extraction, chunking, embeddings, retrieval_service, generation_service | test_extraction, test_ingestion_service, test_retrieval_service, test_generation_verification | V + I(B) |
| O5 | Orchestrator + 3 specialists | agents/orchestrator.py; retrieval/memory/verification services | test_orchestrator, test_memory_service, test_generation_verification | V |
| O6 | OpenRouter configurable inference | integrations/openrouter.py; config model ids | test_openrouter_adapter (fault injection) | V; live B |
| O7 | Evaluate vs conventional RAG | evaluation/ (corpus, metrics, scoring, runner, offline_retrieval) | test_evaluation; offline report produced | V (offline); live B |

## Functional requirements (blueprint IDs)

| FR | Requirement | Implementation | Test | Level |
|---|---|---|---|---|
| FR-001 | Workspaces CRUD | workspace_service, /workspaces | test_workspace_service | V |
| FR-002 | Workspace scoping | RLS + service checks | integration RLS | I(B) |
| FR-003 | Server-side isolation | JWT verify + ownership | test_auth_routes, test_workspace_service | V + I(B) |
| FR-010–014 | Ingestion formats/validation | extraction.py, ingestion_service | test_extraction (real PDF/DOCX) | V |
| FR-015–016 | Chunking + provenance offsets | chunking.py | test_chunking (offset invariant) | V |
| FR-017–018 | Embedding model identity | embeddings.py, embedding table | test_embeddings_real | V; DB I(B) |
| FR-019 | Source/version records | knowledge_repository | test_ingestion_service | V |
| FR-020–028 | Hybrid retrieval, floor, bounds | retrieval_service, SQL functions | test_retrieval_service, offline_retrieval | V + I(B) |
| FR-030–035 | Grounded claims, evidence enforcement | generation_service | test_generation_verification | V |
| FR-040–044 | Separate verification, conflicts | verification_service | test_generation_verification, test_orchestrator | V |
| FR-050–056 | Revision status, corrections, history | memory_service | test_memory_service | V + I(B) |
| FR-060–067 | Deterministic orchestration, traces, config | orchestrator, openrouter, rate_limit | test_orchestrator, test_openrouter_adapter, test_observability_ratelimit | V |
| FR-070–076 | UI workflows | pages/*, AnswerPanel, MemoryPage, RetrievalInspector, ExecutionTrace | frontend component tests (53) | V |

## Non-functional (selected)

| NFR | Status | Evidence |
|---|---|---|
| NFR-004 no secrets | V | SecretStr tests, CI secret-scan, .gitignore |
| NFR-005 server-side authz | V + I(B) | auth tests + RLS integration |
| NFR-006 explicit failure | V | typed errors, fault injection |
| NFR-007 deterministic pipeline | V | chunking/orchestrator determinism tests |
| NFR-008 single process | V | architecture preserved |
| NFR-011 reproducible env | V | uv.lock + package-lock + Dockerfiles |
| NFR-012 documentation | V | README + docs/* |

## Honest gaps
- Live Supabase (RLS/storage/pgvector) and live OpenRouter inference: **BLOCKED**
  on credentials. Integration tests written and skip with stated reasons.
- Full MNEMOS-vs-RAG empirical comparison: **BLOCKED** on live model; offline
  retrieval evaluation produced actual results (see offline_retrieval_report.md).

# CHAPTER FOUR

# RESULTS AND DISCUSSION

This chapter reports the implemented system and the evaluation results as observed. Every figure below comes from a recorded artifact — the evaluation reports, the test suites, the migrations and the live walkthrough — and the failures are reported alongside the successes. The chapter closes with an interpretation of what the results do and do not establish.

## 4.1 The Implemented System

MNEMOS was implemented in full within the approved scope: a React web application over a FastAPI backend, backed by a hosted Supabase PostgreSQL 17 database with pgvector, authentication and private file storage. The system comprises exactly the four approved components — orchestrator, retrieval specialist, memory management specialist and evidence verification specialist — with grounded generation implemented as an operation of the orchestrated pipeline. All 72 identified requirements were addressed; the traceability register maps each to its implementation module and a test naming its identifier.

The functional capabilities verified in the running system are:

1. *Ingestion.* Plain text, Markdown, text-based PDF and Word files (maximum 20 MiB) and interface-written notes are validated, extracted, deduplicated by content hash, chunked (paragraph-window-v1, 1,200 characters, 200 overlap), embedded locally (384-dimensional vectors) and indexed with full provenance. Scanned PDFs without a text layer are rejected with an explanatory message.
2. *Evidence-linked answering.* A question runs the deterministic sequence of Figure 3.2. Answers are decomposed into claims; each claim carries a verification verdict and citations resolving to an exact document version and character range. Figure B.5 (Appendix B) shows a supported answer in which the corrected coordinator fact is returned from version 2 of the source, with the superseded version 1 excluded.
3. *Explicit abstention.* When no passage clears the relevance floor, or the model declines for lack of support, the response is a stated insufficient-evidence outcome, not a fabricated answer (Figure B.7).
4. *Revision memory.* Corrections create successor versions, mark predecessors superseded and preserve the link; superseded passages remain inspectable but are excluded from ordinary retrieval (Figure B.9). No delete path exists for chunks or versions.
5. *Conflict surfacing.* When verification finds incompatible claims, both passages are retained, the answer status becomes "conflict reported", and a conflict record enters the workspace register for the user to resolve or dismiss — the system never chooses a side (Figures B.11 and B.12).
6. *Inspectability.* Every request persists an execution trace (component, operation, status, model, usage, duration) rendered in the interface (Figure B.6), and a usage summary reports measured token counts without inventing cost figures.
7. *Isolation.* Workspaces, conversations and traces are private to their owner, enforced by row-level security in the database and re-checked in services.

### 4.1.1 Verification of the implementation

Table 4.1 summarises the verification actually executed. No count in this table is estimated.

Table 4.1: Verification activities and outcomes

| Activity | Scope | Outcome |
|---|---|---|
| Backend offline suite | Unit, contract, API tests (no network) | 223 passed |
| Backend integration suite | Live hosted Supabase: RLS isolation (user A / user B / anonymous), storage privacy + signed URLs, ingestion→retrieval→correction→revision lifecycle, conversation ownership, live model end-to-end | 24 of 24 passed |
| Frontend suite | Component and logic tests | 53 passed |
| Static gates | ruff, mypy (strict), eslint, tsc (strict) | All clean |
| Browser walkthrough | Register → workspace → upload/note → ask → supported claim + verbatim evidence → trace → correction → superseded/current → revision-aware retrieval; conflict creation and dismissal | Passed; mobile 390/360/768 px verified |
| Live defect discovery | Two schema defects (workspace visibility policy; audit-field foreign keys) and one storage-upload authorisation bug found by live testing | Fixed via reviewed migrations/commits and re-verified |

The live integration pass is materially stronger evidence than the offline suite alone: it exercised the actual row-level-security policies, the actual storage bucket policies and the actual vector-search functions against the hosted database, with two independent user accounts proving isolation. The defects it exposed were real — a newly created workspace was invisible to its owner under the original SELECT policy, and uploads initially ran with anonymous privileges — and each fix was applied as a versioned migration or commit, never a dashboard-only patch.

## 4.2 Evaluation Results

### 4.2.1 Runs and validity

Three live evaluation runs were executed on the fixed dataset `mnemos-eval-v1` (eight evaluation cases; Section 3.2.13). Table 4.2 records their status.

Table 4.2: Evaluation runs

| Run | Date | Provider / model | Status |
|---|---|---|---|
| 1 | 2026-11-22 | OpenRouter / baidu/ernie-5.5-flash-preview:free | Confounded: aggressive rate limits and schema-invalid outputs aborted several generation/verification calls. Retained as a provider-capability finding, not an architecture finding |
| 2 | 2026-11-22 | Google / gemini-3.1-flash-lite | Valid comparison; all 16 asks completed. Usage accounting undercounted the verification call (a tracing defect fixed before run 3) |
| 3 | 2026-11-23 | Google / gemini-3.1-flash-lite | **Authoritative.** Corrected usage accounting; every behavioural outcome of run 2 replicated exactly |

Run 1 is reported rather than discarded because it is itself evidence: the architecture degraded honestly under an unreliable model — explicit error and unverified statuses, never fabricated success — but the model could not execute the design, which motivated the provider-configurability decision (ADR-015). The comparison of systems is therefore taken from run 3, in which both systems used the same provider, model, corpus, retrieval configuration (RRF k = 60, floor 0.30, k = 5) and machine.

### 4.2.2 Aggregate results

Table 4.3 presents the authoritative aggregate results (run 3). Bold marks the better value only where the difference is meaningful; ties are stated as ties.

Table 4.3: MNEMOS versus conventional RAG baseline (run 3, 8 cases each)

| Metric | MNEMOS | Baseline RAG |
|---|---|---|
| Answer accuracy | 0.667 | 0.500 |
| Behaviour accuracy | 0.750 | 0.375 |
| Attribution precision | 0.563 | 0.000 |
| Evidence coverage | 0.625 | 0.000 |
| Appropriate abstention | 1.000 | 0.000 |
| False abstention rate | 0.167 | 0.000 |
| Conflict detection recall | 1.000 | 0.000 |
| Update correctness | 1.000 | 1.000 |
| Latency, median (ms) | 12,246 | 10,353 |
| Latency, p95 (ms) | 22,218 | 19,006 |
| Model calls (traced) | 13 | 8 |
| Prompt tokens | 6,711 | 2,033 |
| Completion tokens | 1,411 | 154 |

Retrieval quality against ground-truth chunks, shared by both systems: recall@5 = 0.75, precision@5 = 0.20, MRR = 0.833, nDCG@5 = 0.769.

### 4.2.3 Per-case results

Aggregates can conceal exactly the scenario failures that motivated the design, so Table 4.4 reports every case. "Behaviour" is the expected-action check (answer / abstain / report conflict / use current); "answer" is the criterion check on content.

Table 4.4: Per-case outcomes (run 3)

| Case | Category | MNEMOS behaviour | MNEMOS answer | MNEMOS attribution | Baseline behaviour | Baseline answer |
|---|---|---|---|---|---|---|
| direct-01 | direct | ✗ false abstention | ✗ | — | ✗ (wrong content) | ✗ |
| direct-02 | direct | ✓ | ✓ | 1.0 | ✓ | ✓ |
| direct-03 | direct | ✓ | ✓ | 1.0 | ✓ | ✓ |
| multi-01 | multi-passage | ✗ incomplete | ✗ | 1.0 | ✗ | ✗ |
| revised-01 | revised | ✓ used current | ✓ | 1.0 | ✓ | ✓ |
| conflict-01 | conflict | ✓ reported | ✓ | 0.5 | ✗ silently picked one | ✗ |
| unanswerable-01 | unanswerable | ✓ abstained | ✓ | — | ✗ answered unsupported | ✗ |
| unanswerable-02 | unanswerable | ✓ abstained | ✓ | — | ✗ answered unsupported | ✗ |

Two MNEMOS failures deserve emphasis because they replicated across runs 2 and 3 and are properties of the design as configured, not noise:

- *direct-01 (false abstention).* Asked who the course coordinator is, the generation step declined although a supporting passage was retrieved. The verification-first design converts an answerable question into a refusal when the generator is insufficiently confident — a real usability cost of conservative grounding, measured here as a false-abstention rate of 0.167 (one of six answerable cases).
- *multi-01 (incomplete multi-passage answer).* The question required combining the submission procedure and the coordinator from two documents. The claims produced were correctly attributed (attribution 1.0) but the combined answer missed a required criterion. Claim-level decomposition does not by itself guarantee completeness across passages.

The baseline's zero attribution is by construction — it produces plain text without claim-level citations — and its failures on the conflict and unanswerable cases are the behaviours the literature predicts: it silently selected one of two incompatible defence dates, and it answered both questions the corpus cannot answer.

## 4.3 Discussion

### 4.3.1 What the results establish

The evaluation supports four bounded conclusions on this dataset and model. First, the provenance and verification machinery works as designed under live conditions: every answered claim carried verification-established evidence resolving to a real stored passage, and abstention, supersession and conflict reporting each fired correctly in their scenarios and in the browser walkthrough. The research gap of Section 2.2.5 was instantiated and shown to function. Second, the safety-relevant behaviours differ sharply from the baseline: appropriate abstention (1.0 vs 0.0) and conflict recall (1.0 vs 0.0) are the clearest measured advantages — the baseline fabricated answers to unanswerable questions and silently resolved a genuine contradiction, exactly the failure modes documented by Liu et al. (2023) and Barnett et al. (2024). For a personal knowledge system, where a confident wrong answer about a deadline is worse than a refusal, this is the project's principal empirical finding. Third, answer accuracy improved modestly (0.667 vs 0.500), but one case either way moves the figure by 0.125; the honest reading is that the design did not degrade accuracy while adding attribution and safety behaviours, and a larger set is needed before any accuracy claim generalises. Fourth, the tie on update correctness (1.0 vs 1.0) is informative: the baseline shares the supersession-filtered retrieval, so returning the current deadline is largely a retrieval property; what MNEMOS adds is the preserved, inspectable history (Figure B.9), which the evaluation's answer-focused measures do not capture.

### 4.3.2 Costs and trade-offs

The verification call and claim-structured output are not free. MNEMOS consumed roughly 3.3 times the prompt tokens and 9 times the completion tokens of the baseline (6,711 vs 2,033; 1,411 vs 154), made 13 traced model calls to the baseline's 8, and was slower at both the median (+1.9 s) and the tail (+3.2 s at p95). Run 2 had shown a lower MNEMOS p95; that observation did not replicate in run 3 and is not claimed. No cost in currency is reported because provider pricing was not recorded; the evaluation ran on a free tier at zero charge, and token counts are the measured proxy. Implementation complexity is likewise a real cost: the four-component pipeline, its schemas and trace persistence are substantially more code than a retrieve-and-generate loop. Whether the trade is worth it depends on the use case: for casual question answering the baseline's speed and economy may suffice; for a knowledge workspace whose answers inform decisions — the target of this project — the measured refusal and conflict behaviours are the point, and their cost is stated rather than hidden.

### 4.3.3 The multi-agent hypothesis

The proposal treated decomposition as a hypothesis to be tested. The evidence is mixed. The separation of verification from generation demonstrably produced the abstention and conflict behaviours the baseline lacks, and deterministic control flow made every run reproducible and every failure attributable to a named step (Figure B.6). But the comparison cannot isolate the decomposition itself: the baseline differs in claim structure, verification and revision instructions together, so the measured advantage belongs to the combination, not to "multiple agents" as such; and the false abstention on direct-01 shows a cost of the same separation. The defensible conclusion is that this particular decomposition delivered checkable safety behaviours at a measured token and latency cost on a small corpus. A claim of general multi-agent superiority is not supported and is not made.

### 4.3.4 Provider capability as an engineering finding

Run 1 contributed a finding outside the original plan: reliable structured output is a hard dependency, and a model that cannot honour the schema breaks verification regardless of the design's quality. The system degraded explicitly (error/unverified statuses, no fabricated success), validating the failure-handling requirements, but the comparison was unusable until a schema-capable model was configured. This is direct evidence for configurable model access and logged model identity, echoing Chen et al. (2024): the serving model is part of the system under test and must be recorded, not assumed.

### 4.3.5 Limitations of the evidence

The results are bounded by eight cases, one small synthetic corpus, one model per run and a single machine. The verifier is itself a model, so its judgements are best-effort; attribution precision was scored against ground-truth relevance, not human adjudication of every verdict. No user study was conducted. The revision scenario applied supersession explicitly, so revised-01 measures revision-aware retrieval, not automatic revision detection. Latency includes residential-network round-trips to hosted services and is not an architecture benchmark. The free-tier provider may use inputs for training, constraining deployment with real personal data until a paid tier or different provider is configured. These limits are carried into Chapter Five.

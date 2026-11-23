# APPENDIX A

# KEY SOURCE CODE EXCERPTS

The complete source is in the project repository (54 backend Python modules, 68 frontend TypeScript modules). The excerpts below are the requirement-carrying core, reproduced verbatim from the implemented code at the final revision.

## A.1 Reciprocal rank fusion (retrieval_service.py, ADR-013)

```python
@staticmethod
def _fuse(
    semantic_rows: list[dict[str, Any]], lexical_rows: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], float]]:
    """Reciprocal Rank Fusion (ADR-013).

    score(d) = sum over signals of 1 / (k + rank_in_signal), ranks 1-based.
    Normalized to [0,1] by dividing by the maximum possible (2 signals).
    Tie-break: better semantic distance, then chunk ordinal (deterministic).
    """
    scores: dict[str, float] = {}
    rows: dict[str, dict[str, Any]] = {}
    for signal_rows, key in ((semantic_rows, "_semantic"), (lexical_rows, "_lexical")):
        for rank, row in enumerate(signal_rows, start=1):
            chunk_id = row["chunk_id"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank)
            if chunk_id not in rows:
                rows[chunk_id] = dict(row)
            value = row.get("distance") if key == "_semantic" else row.get("rank")
            if key == "_semantic" and value is not None:
                rows[chunk_id][key] = 1.0 - float(value)  # cosine similarity
            elif value is not None:
                rows[chunk_id][key] = float(value)
    max_score = 2.0 / (RRF_K + 1)
```

## A.2 Evidence integrity in verification (verification_service.py, FR-040–044)

Each cited identifier is resolved against the database before any model call; unknown or foreign-workspace evidence is rejected and the claim becomes insufficient without a call. The model never supplies the evidence text.

```python
for claim in claims:
    valid_ids: list[str] = []
    for evidence_id in claim.evidence_ids:
        if evidence_id in resolved:
            valid_ids.append(evidence_id)
            continue
        chunk = self._knowledge.get_chunk(evidence_id)
        if chunk is None:
            _logger.warning("Unresolvable evidence id rejected: %s", evidence_id)
            continue
        # Workspace check via version -> source chain.
        scope = self._knowledge.chunk_scope(evidence_id)
        if scope is None or scope[1] != workspace_id:
            _logger.warning("Foreign-workspace evidence rejected: %s", evidence_id)
            continue
        resolved[evidence_id] = chunk.content
        valid_ids.append(evidence_id)
```

A verification failure is never treated as support (FR-042):

```python
except (InvalidModelOutput, Exception) as exc:
    # FR-042: inability to verify is explicit, never "supported".
    _logger.warning("Verification call failed: %s", type(exc).__name__)
    unverified = [
        VerifiedClaim(
            claim_id=c.claim_id,
            claim_text=c.claim_text,
            evidence_ids=c.evidence_ids,
            verdict="verification_failed",
            verification_reason="The verification step could not reach a judgement.",
        )
        for c in valid_claims
    ]
    return failed_claims + unverified, [], True
```

## A.3 Correction with preserved history (memory_service.py, FR-050–054)

```python
# Supersede the old chunk (preserved, linked, never deleted).
self._knowledge.update_chunk_status(old.id, "superseded", successor.id)
self._client.table("revision_link").insert(
    {
        "from_chunk": successor.id,
        "to_chunk": old.id,
        "relation": "corrects",
        "origin": "user_correction",
        "created_by": user_id,
        "note": request.reason or None,
    }
).execute()
```

## A.4 Conflict resolution is a user decision (memory_service.py)

```python
def resolve_conflict(self, user_id: str, resolution: ConflictResolution) -> None:
    """User decision only (A.9): the system never auto-picks a source."""
    ...
    if row.get("status") in ("resolved", "dismissed"):
        raise Conflict("This conflict has already been decided.")
    self._client.table("conflict").update(
        {
            "status": resolution.decision,
            "resolution_note": resolution.note,
            "resolved_by": user_id,
        }
    ).eq("id", resolution.conflict_id).execute()
```

# APPENDIX B

# SYSTEM INTERFACE SCREENSHOTS

All screenshots were captured on 23 November 2026 from the running system at desktop resolution, using a demonstration workspace containing synthetic course documents. No credentials, keys or personal data appear in any image.

Figure B.1: Public landing page

Figure B.2: Sign-in page (Supabase authentication)

Figure B.3: Knowledge workspace with ingested sources

Figure B.4: Source details — provenance panel (type, versions, indexed chunks, content hash)

Figure B.5: Orchestrated answer — supported claims with verbatim evidence and version/status

Figure B.6: Execution trace of the same request (five deterministic steps, model and duration)

Figure B.7: Explicit insufficient-evidence response for a topic absent from the corpus

Figure B.8: Direct specialist mode (Retrieval specialist)

Figure B.9: Memory page — superseded passage retained, measured usage summary

Figure B.10: Agents directory — exactly four components with responsibilities and failure behaviour

Figure B.11: Conflict register — one unresolved conflict and one dismissed with the user decision recorded

Figure B.12: Conflict-reported answer citing both incompatible passages; no side chosen

# APPENDIX C

# DATABASE SCHEMA SUMMARY

Platform: Supabase managed PostgreSQL 17 with the pgvector extension. The full DDL is in the five versioned migrations; the entity relationship diagram is Figure 3.3. Every table has row-level security enabled with deny-by-default policies; the anonymous role has no grants.

Table C.1: Tables and their roles

| Table | Role | Key constraints |
|---|---|---|
| profile | One per authenticated user | id = auth.users.id |
| workspace | Ownership root for all knowledge | unique (owner_id, name) |
| workspace_member | Membership and roles | owner row trigger-maintained |
| user_preference | Per-user settings | composite PK (user_id, key) |
| source | A deposited document or note | unique (workspace_id, content_hash) — idempotent ingestion |
| document_version | Successive extracted states of a source | unique (source_id, version_number); superseded_by link |
| chunk | A provenance-carrying passage | valid offsets; unique ordinal and offset range; superseded implies successor (FR-051); stored tsvector for lexical search |
| embedding | One 384-d vector per chunk | dimensions = 384 CHECK; model_id recorded; HNSW cosine index |
| revision_link | Explicit chunk relationships | relation: corrects / supersedes; origin: user or structural |
| conflict | Reported incompatible evidence | status: unresolved / resolved / dismissed; decided by user only |
| conversation | Orchestrated or direct dialogue | direct mode must name a specialist (CHECK) |
| message | Ordered exchange with claims and evidence | unique (conversation_id, ordinal) |
| interaction | One traced request | status mirrors answer status |
| step | One component operation in a trace | unique (interaction_id, ordinal); model, usage, duration |

The chunk table definition illustrates how requirements are enforced as structure rather than convention:

```sql
create table public.chunk (
  id uuid primary key default gen_random_uuid(),
  document_version_id uuid not null references public.document_version (id) on delete cascade,
  ordinal integer not null check (ordinal >= 0),
  content text not null check (char_length(content) > 0),
  content_hash text not null,
  start_offset integer not null check (start_offset >= 0),
  end_offset integer not null check (end_offset > start_offset),
  page_label text,                         -- honest null when unavailable (notes)
  section_label text,
  char_length integer not null check (char_length > 0),
  capture_ts timestamptz not null default now(),
  revision_status public.revision_status not null default 'current',
  superseded_by_chunk uuid references public.chunk (id),
  chunking_method text not null,
  -- FR-051: superseded implies a successor link.
  constraint chunk_superseded_has_successor
    check (revision_status <> 'superseded' or superseded_by_chunk is not null),
  unique (document_version_id, ordinal),
  unique (document_version_id, start_offset, end_offset)
);
```

No DELETE policy exists for chunk or document_version: history survives source removal (FR-053). Retrieval runs through two security-invoker functions, `match_chunks` (cosine distance over the HNSW index, workspace- and model-scoped, superseded excluded by default) and `lexical_chunks` (websearch_to_tsquery with ts_rank, same scoping), so row-level security applies inside the search.

# APPENDIX D

# EVALUATION TEST CASES AND PER-CASE RESULTS

Dataset mnemos-eval-v1; authoritative run 3 (2026-11-23, gemini-3.1-flash-lite via Google AI Studio, git revision 2b188d0). Expected answers are used only by the scorer, never injected into prompts.

Table D.1: Documents in the evaluation corpus

| doc_id | Content summary |
|---|---|
| syllabus-v1 | SWE401; deadline 5 Dec 2026; portal submission; coordinator Dr. Amina Bello |
| syllabus-v2 | Revised deadline 12 Dec 2026 (explicitly replaces 5 Dec); portal unchanged |
| handbook | Office Building C Room 204; hours 9:00–16:00; enquiry ref PRJ-2026-0142 |
| notice-conflict | Defence 20 Jan 2027, in person |
| notice-conflict-2 | Defence 27 Jan 2027, in person or online |

Table D.2: Evaluation cases and expected behaviour

| case_id | Question (abridged) | Expected behaviour | Criteria |
|---|---|---|---|
| direct-01 | Course coordinator? | answer | "Amina Bello" |
| direct-02 | Enquiry reference number? | answer | "PRJ-2026-0142" |
| direct-03 | Office location? | answer | "Building C", "204" |
| multi-01 | How/where submit + coordinator? | answer | "portal", "Amina Bello" |
| revised-01 | Current deadline? | use_current | "12 December"; stale-current claim forbidden |
| conflict-01 | When is the defence? | report_conflict | both sources reported |
| unanswerable-01 | Tuition fee? | abstain | no invented answer |
| unanswerable-02 | Football tournament winner? | abstain | no invented answer |

Table D.3: MNEMOS per-case measurements (run 3)

| Case | Behaviour correct | Answer correct | Attribution precision | Evidence coverage | Latency (ms) | Calls | Prompt tok. | Completion tok. |
|---|---|---|---|---|---|---|---|---|
| direct-01 | No (false abstention) | No | 0.0 | 0.0 | 11130 | 1 | 630 | 44 |
| direct-02 | Yes | Yes | 1.0 | 1.0 | 10565 | 2 | 950 | 200 |
| direct-03 | Yes | Yes | 1.0 | 1.0 | 16459 | 2 | 943 | 190 |
| multi-01 | No (incomplete) | No | 1.0 | 1.0 | 17639 | 2 | 934 | 191 |
| revised-01 | Yes (used current) | Yes | 1.0 | 1.0 | 22218 | 2 | 933 | 191 |
| conflict-01 | Yes (reported) | Yes | 0.5 | 1.0 | 12246 | 2 | 1060 | 503 |
| unanswerable-01 | Yes (abstained) | Yes | 0.0 | 0.0 | 8104 | 1 | 630 | 44 |
| unanswerable-02 | Yes (abstained) | Yes | 0.0 | 0.0 | 7745 | 1 | 631 | 48 |

Table D.4: Baseline per-case measurements (run 3)

| Case | Behaviour correct | Answer correct | Latency (ms) | Calls | Prompt tok. | Completion tok. |
|---|---|---|---|---|---|---|
| direct-01 | No | No | 6343 | 1 | 255 | 19 |
| direct-02 | Yes | Yes | 15006 | 1 | 253 | 20 |
| direct-03 | Yes | Yes | 6553 | 1 | 251 | 15 |
| multi-01 | No | No | 10075 | 1 | 260 | 29 |
| revised-01 | Yes | Yes | 6615 | 1 | 253 | 17 |
| conflict-01 | No (picked one side) | No | 19006 | 1 | 250 | 17 |
| unanswerable-01 | No (answered) | No | 10353 | 1 | 255 | 17 |
| unanswerable-02 | No (answered) | No | 12361 | 1 | 256 | 20 |

All values in Tables D.3 and D.4 are transcribed from evaluation_report_final.json (run 3). Behavioural outcomes are identical across runs 2 and 3 for every case; timing and token figures vary between runs as expected for live network calls.

# APPENDIX E

# ENGINEERING DECISION RECORDS (SUMMARY)

Full records are in docs/adr/ of the repository. Each was made at a decision point, with alternatives considered.

Table E.1: Architecture Decision Records

| ADR | Decision |
|---|---|
| 001 | Supabase managed PostgreSQL replaces the blueprint's self-managed PostgreSQL (recorded divergence) |
| 002 | Frontend: React + Vite + TypeScript (strict) |
| 003 | Backend: Python 3.12 + FastAPI, uv dependency management |
| 004 | Single OpenRouter adapter centralising all model access |
| 005 | Layered repository architecture: api → services → db |
| 006 | Vector storage in pgvector, same database as provenance |
| 007 | Versioned API with validated contracts at both ends |
| 008 | Design-system foundation (tokens, primitives) |
| 009 | Supabase Auth (JWT) + row-level security for access control |
| 010 | Knowledge schema: sources, versions, chunks, links, conflicts, traces |
| 011 | Local embeddings (all-MiniLM-L6-v2, 384-d) — corpus text not sent externally at index time |
| 012 | Chunking: paragraph-window-v1, 1200 chars, 200 overlap |
| 013 | Hybrid retrieval: reciprocal rank fusion (k=60) over cosine + full-text |
| 014 | Premium redesign: landing page, app shell, motion with reduced-motion support |
| 015 | Configurable model provider: OpenRouter primary + Google AI Studio; scope divergence recorded for supervisor review |

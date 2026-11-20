# PROVENANCE_MODEL.md — MNEMOS Provenance and Evidence Identity

## The evidence reference (unit of currency)

One stable identity survives the entire pipeline (cross-phase requirement 2):

```
ingestion → chunking → embedding → retrieval → generation → verification → display
```

Contract: `backend/src/mnemos/contracts/knowledge.py::EvidenceReference`
(mirrored in the frontend). Fields:

| Field | Meaning |
|---|---|
| `chunk_id` | stable UUID of the exact passage |
| `source_id` | the original user-submitted material |
| `document_version_id` + `version_number` | the exact version, not just the source |
| `workspace_id` | authorization scope |
| `ordinal` | position within the version |
| `location.start_offset` / `end_offset` | exact character range in normalized extracted text |
| `location.page_label` | e.g. "p. 7" for PDFs; **null for notes** (honest unavailability) |
| `location.section_label` | heading context where available |
| `capture_ts` | when the passage was captured |
| `revision_status_at_retrieval` | status as it stood at retrieval time (historical answers remain explainable) |

## Invariants (tested)

1. **Offset reconstruction**: `extracted_text[start:end] == chunk.content`
   for every chunk (unit-tested across paragraph/sentence/hard splits).
2. **No anonymous fragments**: every chunk carries version id, ordinal,
   offsets, hash, chunking method.
3. **No invented references**: generation may only cite evidence ids supplied
   to it; verification resolves ids against the database and rejects unknown,
   foreign or wrong-version references (Phase 3C).
4. **Versions are immutable**: corrections create new versions/chunks; old
   rows survive with `superseded` status and a successor link (FR-053).
5. **Model identity**: every embedding records model id/version/dimensions;
   searches filter by model — incomparable vectors never mix (FR-018).

## Location strategies per source type

| Source | Location strategy |
|---|---|
| PDF | page spans from per-page extraction (`p. N`) + character offsets |
| Markdown | heading spans (best-effort section labels) + character offsets |
| Plain text | character offsets; page/section null |
| Note | character offsets; page/section null |

## Revision relationships (Phase 4A)

`revision_link(from_chunk, to_chunk, relation, origin)`:
- relations: supersedes | corrects | contradicts | confirms | derived_from
- origins: user_correction | version_succession | system_detection
- created only by explicit user action or structural succession — never
  inferred silently.

`conflict` records candidate conflicts with ≥2 chunk ids, detection method
and resolution state; the system reports, never auto-resolves (FR-044/055).

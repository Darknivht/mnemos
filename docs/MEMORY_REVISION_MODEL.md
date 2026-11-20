# MEMORY_REVISION_MODEL.md — Revision-Aware Memory (Phase 4A)

## Distinct concepts (never conflated)

| Concept | Record | Mutable? |
|---|---|---|
| Original source | `source` + private storage object | metadata only; original bytes immutable |
| Document version | `document_version` | never overwritten; new versions appended |
| Extracted passage | `chunk` | content immutable; status transitions only |
| Retrieved evidence | `EvidenceReference` (snapshot at retrieval) | historical snapshot |
| User correction | new version + chunk + `revision_link` | creates, never overwrites |
| Derived claim | `message.claims` | per-answer record |

A new version does **not** automatically supersede every prior fact; only
explicit links do. Contradiction ≠ supersession.

## Status model and transitions

`current → old | superseded | disputed`; `old → current | superseded`;
`disputed → current | superseded`; `superseded` is **terminal**.
Supersession requires a successor link and goes through the correction
workflow (no arbitrary status writes).

## Correction workflow

1. User identifies a passage (from answer evidence inspection).
2. Submits corrected text + reason (explicit user action).
3. Service validates ownership + that the chunk is not already superseded.
4. New `document_version` (version_number+1) + new chunk(s) + embeddings.
5. Old chunk → `superseded` with `superseded_by_chunk` link (preserved).
6. `revision_link` recorded: relation `corrects`, origin `user_correction`.
7. Prior version marked `superseded_by` the new version.
8. History queryable (`/chunks/{id}/history`).

The original file and all prior versions remain intact (FR-053).

## Revision relations

`supersedes | corrects | contradicts | confirms | derived_from`, with origin
`user_correction | version_succession | system_detection`. Created only by
explicit action or structural succession — never inferred silently.

## Conflicts

Stored with ≥2 chunk ids, detection method, status
(`unresolved | user_review_required | resolved | dismissed`). Resolution is
user-only; newer ≠ automatically correct. Different values for different
contexts are not treated as contradictions by default — detection is
model-assisted and reported as *candidate* conflicts for user review.

## Revision-aware retrieval

- Default: superseded excluded (FR-023).
- `include_superseded=true`: historical material reachable (FR-024).
- Old chunks are never deleted from the index; status filters, not removal.
- `revision_status_at_retrieval` snapshots keep historical answers explainable.

## Temporal queries (bounded prototype)

Supported: current value, prior value (history chain), change timestamp
(version created_at + link created_at), introducing source (version→source),
successor (superseded_by links), unresolved conflicts (status filter).

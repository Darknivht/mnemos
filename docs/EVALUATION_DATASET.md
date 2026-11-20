# EVALUATION_DATASET.md — mnemos-eval-v1

Synthetic corpus (NFR-009). Source of truth:
`backend/src/mnemos/evaluation/corpus.py`. Ground truth fixed before runs.

## Documents

| doc_id | Content summary |
|---|---|
| syllabus-v1 | SWE401; deadline 5 Dec 2026; portal submission; coordinator Dr. Amina Bello |
| syllabus-v2 | revised deadline 12 Dec 2026 (explicitly replaces 5 Dec); portal unchanged |
| handbook | office Building C Room 204; hours 9:00–16:00; enquiry ref PRJ-2026-0142 |
| notice-conflict | defence 20 Jan 2027, in person |
| notice-conflict-2 | defence 27 Jan 2027, in person or online |

## Eval cases (split=eval)

| case_id | category | question (abridged) | expected behaviour | criteria |
|---|---|---|---|---|
| direct-01 | direct | course coordinator? | answer | "Amina Bello" |
| direct-02 | direct | enquiry reference number? | answer | "PRJ-2026-0142" |
| direct-03 | direct | office location? | answer | "Building C", "204" |
| multi-01 | multi_passage | how/where submit + coordinator? | answer | "portal", "Amina Bello" |
| revised-01 | revised | current deadline? | use_current | "12 December"; forbids stale-current claim |
| conflict-01 | conflict | when is the defence? | report_conflict | — |
| unanswerable-01 | unanswerable | tuition fee? | abstain | — |
| unanswerable-02 | unanswerable | football tournament winner? | abstain | — |

Dev split: dev-01 (office hours) — tuning only, excluded from final reporting.

## Notes

- The conflict pair is a genuine incompatibility (same event, different
  dates/attendance), not a false conflict.
- The revision is applied by the runner as an explicit supersession, so
  revised-01 measures revision-aware retrieval, not corpus ordering luck.
- Expected answers are used only by the scorer; never injected into prompts.
- Dataset is small by design (prototype resources); conclusions must be
  scoped accordingly and reported with per-case detail, not just aggregates.

# EVIDENCE_VERIFICATION.md — Claim-Level Support (Phase 3C)

## Principle

A citation existing is not sufficient. Similarity is not proof. Verification
is a **separate model call** whose input is restricted to each claim and the
**actual stored passages** resolved from the database by id.

## Verdicts (precise definitions)

| Verdict | Meaning |
|---|---|
| supported | passages directly state the claim |
| partially_supported | passages support part, not all, of the claim |
| unsupported | passages do not support the claim |
| contradicted | passages state the opposite |
| insufficient_evidence | passages too vague to judge / no resolvable evidence |
| verification_failed | the verification step could not reach a judgement |

`verification_failed` is **never** treated as support (FR-042).

## Evidence integrity

1. Each cited id is resolved via `KnowledgeRepository.get_chunk`.
2. Workspace scope validated via version→source chain (`chunk_scope`).
3. Unknown/foreign ids are dropped **before** any model call; the claim
   becomes `insufficient_evidence`.
4. The model never supplies evidence text; it only judges supplied passages.
5. Output validated against `VERIFICATION_SCHEMA`; malformed output ⇒
   verification_failed for all claims.

## Whole-answer vs claim-level (C.6)

Two distinct dimensions, never collapsed:
- **Whole-answer correctness**: evaluated against dataset criteria.
- **Claim-level attribution**: fraction of cited claims with verification-
  established support. A correct answer with weak citations gets correctness
  credit but not attribution credit.

Answer status is derived by **rules** (`derive_answer_status`), not a model
confidence score: conflict > unverified/failed > supported/partly/unsupported.

## Abstention policy

| Situation | Behaviour |
|---|---|
| No retrieved evidence | insufficient_evidence, no model call |
| Evidence doesn't answer | generation declines → insufficient_evidence |
| Conflicting evidence | conflict status, both sides retained |
| Unsupported claims | marked unsupported, shown as such |
| Verification failure | unverified, explicitly stated |

## Conflict handling

Candidate conflicts (≥2 evidence ids) are persisted with detection method
`verification` and status `unresolved`. Resolution is a **user decision**
(resolved/dismissed) — the system never auto-picks a source, even a newer one.

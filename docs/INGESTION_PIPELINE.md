# INGESTION_PIPELINE.md — Controlled Ingestion (Phase 2B/2C)

## Lifecycle

```
submit → auth (JWT) → workspace ownership → size/type validation (sniffed)
       → sha256 → idempotency check (workspace_id, content_hash)
       → store original (private bucket, user-scoped path)
       → source record (status: extracting)
       → extraction (parser per media type, page/section spans)
       → document_version (extracted_text + extraction_meta)
       → chunking (status: chunking) → embeddings (status: indexing)
       → persist chunks + vectors → status: ready
failure at any step → status: failed + sanitized error (never secrets)
```

## Supported inputs

| Type | Parser | Location strategy |
|---|---|---|
| .txt | plain-text (UTF-8, cp1252 fallback) | char offsets |
| .md | markdown (heading spans) | char offsets + section labels |
| .pdf (text-based) | pypdf, per-page extraction | char offsets + `p. N` |
| .docx | python-docx paragraphs | char offsets |
| note | direct text | char offsets, no pages |

Scanned PDFs (no extractable text) are **rejected** — OCR is not implemented.
Encrypted PDFs are rejected unless decryptable with an empty password.

## Security

- MIME sniffing (magic bytes) cross-checked against declared type.
- Filename sanitization (path traversal stripped, unsafe chars replaced).
- 20 MiB limit enforced before processing; 2M-char extracted-text cap.
- Originals stored privately at `<user>/<workspace>/<source>/v1/<name>`.
- Uploaded content is never executed; parsers treat input as data.
- Content hash idempotency: retries never duplicate sources.

## Chunking (ADR-012)

`paragraph-window-v1`: paragraph-aware windows ≤1200 chars, 200-char overlap,
sentence-boundary preference, exact `[start,end)` offsets (reconstruction
invariant tested), sha256 per chunk, page/section labels from extraction spans.

## Embeddings (ADR-011)

Local `all-MiniLM-L6-v2` (384-d, verified). NOT OpenRouter (incompatible
endpoint). Dimension validated before storage; model id recorded per vector;
upsert on chunk_id makes retries duplicate-safe.

## Deletion

Owner-only source deletion cascades versions → chunks → embeddings (FK), then
removes the storage object. A failed storage delete is logged for cleanup —
records are never silently orphaned. Corrections never delete (Phase 4A).

## Re-indexing

Model/strategy changes require: new migration if dimensions change, explicit
reprocess of affected versions, recorded `processing_config`. Old vectors are
never mixed with new (model-scoped search). No silent index replacement.

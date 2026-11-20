"""Controlled ingestion service (Phase 2B/2C, FR-010..019).

Lifecycle: validate → hash → idempotency check → store original (private
bucket) → source + version records → extract → chunk → embed → persist →
status transitions. Every step is ownership-checked; failures are explicit
and sanitized. Retries are idempotent via (workspace_id, content_hash).

The service is synchronous and single-process (NFR-008); documents are
bounded (20 MiB / 2M chars) so no queue infrastructure is justified yet.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass

from supabase import Client

from mnemos.contracts.knowledge import SourceDetail, SourceRecord
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.repository import WorkspaceRepository
from mnemos.errors import NotFound, ValidationFailure
from mnemos.integrations.embeddings import Embedder, get_embedder
from mnemos.logging import get_logger
from mnemos.services.chunking import CHUNKING_METHOD, ChunkingConfig, chunk_text
from mnemos.services.extraction import ExtractionResult, get_extractor, sniff_media_type

_logger = get_logger("mnemos.ingestion")

MAX_FILE_BYTES = 20 * 1024 * 1024  # matches storage bucket limit
_SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._ -]+")


def sanitize_filename(filename: str) -> str:
    name = filename.replace("\\", "/").split("/")[-1]
    name = _SAFE_FILENAME.sub("_", name).strip(" .")
    return name[:180] or "upload"


def content_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class IngestionOutcome:
    source: SourceRecord
    chunk_count: int
    duplicate: bool = False


class IngestionService:
    def __init__(
        self,
        client: Client,
        knowledge: KnowledgeRepository,
        workspaces: WorkspaceRepository,
        embedder: Embedder | None = None,
        chunking: ChunkingConfig | None = None,
    ) -> None:
        self._client = client
        self._knowledge = knowledge
        self._workspaces = workspaces
        self._embedder = embedder or get_embedder()
        self._chunking = chunking or ChunkingConfig()

    def _require_workspace(self, workspace_id: str, user_id: str) -> None:
        workspace = self._workspaces.get(workspace_id)
        if workspace is None:
            raise NotFound("Workspace not found.")
        # Members may read; only the owner may ingest (RLS write policies agree).
        if workspace.owner_id != user_id:
            raise NotFound("Workspace not found.")

    def _fail(self, source_id: str, message: str) -> None:
        try:
            self._knowledge.update_source(
                source_id, {"processing_status": "failed", "processing_error": message[:500]}
            )
        except Exception:
            _logger.exception("Could not record failure status for source %s", source_id)

    def ingest_document(
        self,
        user_id: str,
        workspace_id: str,
        data: bytes,
        filename: str,
        declared_media_type: str | None,
    ) -> IngestionOutcome:
        self._require_workspace(workspace_id, user_id)
        if not data:
            raise ValidationFailure("The uploaded file is empty.")
        if len(data) > MAX_FILE_BYTES:
            raise ValidationFailure("The file exceeds the 20 MiB limit.")
        media_type = sniff_media_type(data, filename, declared_media_type)
        safe_name = sanitize_filename(filename)
        digest = content_hash(data)

        existing = self._knowledge.find_source_by_hash(workspace_id, digest)
        if existing is not None:
            return IngestionOutcome(
                source=existing,
                chunk_count=self._knowledge.count_chunks(existing.id),
                duplicate=True,
            )

        source_id = str(uuid.uuid4())
        version_id = str(uuid.uuid4())
        storage_path = f"{user_id}/{workspace_id}/{source_id}/v1/{safe_name}"

        source = self._knowledge.create_source(
            {
                "id": source_id,
                "workspace_id": workspace_id,
                "owner_id": user_id,
                "source_type": "document",
                "title": safe_name,
                "original_filename": safe_name,
                "media_type": media_type,
                "byte_size": len(data),
                "content_hash": digest,
                "storage_path": storage_path,
                "processing_status": "extracting",
                "processing_config": self._chunking.as_dict(),
            }
        )
        try:
            # Store the ORIGINAL bytes privately before any processing (B.3).
            self._client.storage.from_("documents").upload(
                storage_path, data, {"content-type": media_type, "upsert": "false"}
            )
            extraction = get_extractor(media_type).extract(data, safe_name)
            return self._process_extraction(
                source, version_id, storage_path, digest, extraction, user_id
            )
        except ValidationFailure as exc:
            self._fail(source.id, exc.message)
            raise
        except Exception as exc:
            self._fail(source.id, "Processing failed.")
            _logger.exception("Ingestion failed for source %s", source.id)
            raise ValidationFailure("Processing failed; the source was marked as failed.") from exc

    def create_note(
        self, user_id: str, workspace_id: str, title: str, content: str
    ) -> IngestionOutcome:
        self._require_workspace(workspace_id, user_id)
        normalized = content.strip()
        if not normalized:
            raise ValidationFailure("The note is empty.")
        data = normalized.encode("utf-8")
        digest = content_hash(data)
        existing = self._knowledge.find_source_by_hash(workspace_id, digest)
        if existing is not None:
            return IngestionOutcome(
                source=existing,
                chunk_count=self._knowledge.count_chunks(existing.id),
                duplicate=True,
            )
        source_id = str(uuid.uuid4())
        version_id = str(uuid.uuid4())
        source = self._knowledge.create_source(
            {
                "id": source_id,
                "workspace_id": workspace_id,
                "owner_id": user_id,
                "source_type": "note",
                "title": title.strip()[:300],
                "media_type": "text/plain",
                "byte_size": len(data),
                "content_hash": digest,
                "processing_status": "extracting",
                "processing_config": self._chunking.as_dict(),
            }
        )
        try:
            extraction = ExtractionResult(
                text=normalized, meta={"parser": "note", "page_count": None}
            )
            return self._process_extraction(source, version_id, None, digest, extraction, user_id)
        except ValidationFailure as exc:
            self._fail(source.id, exc.message)
            raise
        except Exception as exc:
            self._fail(source.id, "Processing failed.")
            _logger.exception("Note ingestion failed for source %s", source.id)
            raise ValidationFailure("Processing failed; the note was marked as failed.") from exc

    def _process_extraction(
        self,
        source: SourceRecord,
        version_id: str,
        storage_path: str | None,
        digest: str,
        extraction: ExtractionResult,
        user_id: str,
    ) -> IngestionOutcome:
        self._knowledge.create_version(
            {
                "id": version_id,
                "source_id": source.id,
                "version_number": 1,
                "content_hash": digest,
                "storage_path": storage_path,
                "extracted_text": extraction.text,
                "extraction_meta": extraction.meta,
                "created_by": user_id,
            }
        )
        self._knowledge.update_source(source.id, {"processing_status": "chunking"})
        drafts = chunk_text(extraction.text, extraction.pages, self._chunking)
        if not drafts:
            raise ValidationFailure("No chunks could be produced from the content.")
        chunks = self._knowledge.insert_chunks(version_id, drafts, CHUNKING_METHOD)

        self._knowledge.update_source(source.id, {"processing_status": "indexing"})
        vectors = self._embedder.embed([c.content for c in chunks])
        self._knowledge.insert_embeddings(
            [c.id for c in chunks],
            vectors,
            self._embedder.model_id,
            "",
            self._embedder.dimensions,
        )
        updated = self._knowledge.update_source(
            source.id, {"processing_status": "ready", "processing_error": None}
        )
        return IngestionOutcome(source=updated or source, chunk_count=len(chunks))

    # --- queries ---

    def list_sources(self, user_id: str, workspace_id: str) -> list[SourceRecord]:
        self._require_workspace(workspace_id, user_id)
        return self._knowledge.list_sources(workspace_id)

    def get_detail(self, user_id: str, source_id: str) -> SourceDetail:
        source = self._knowledge.get_source(source_id)
        if source is None:
            raise NotFound("Source not found.")
        self._require_workspace(source.workspace_id, user_id)
        versions = self._knowledge.list_versions(source_id)
        return SourceDetail(
            source=source,
            versions=versions,
            chunk_count=self._knowledge.count_chunks(source_id),
        )

    def delete_source(self, user_id: str, source_id: str) -> None:
        """Owner-initiated deletion. Cascades remove versions/chunks/embeddings
        (FK on delete cascade); the original storage object is removed after
        the records so a failed storage delete never orphans records silently.
        Revision history of OTHER sources is unaffected (FR-053 applies to
        corrections, not to explicit owner deletion of a whole source)."""
        source = self._knowledge.get_source(source_id)
        if source is None:
            raise NotFound("Source not found.")
        self._require_workspace(source.workspace_id, user_id)
        if not self._knowledge.delete_source(source_id):
            raise NotFound("Source not found.")
        if source.storage_path:
            try:
                self._client.storage.from_("documents").remove([source.storage_path])
            except Exception:
                # Records are gone; log for manual cleanup rather than fail the user.
                _logger.warning(
                    "Storage object cleanup pending for path hash %s",
                    content_hash(source.storage_path.encode())[:12],
                )

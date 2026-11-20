"""Memory management service (Phase 4A, FR-050..056).

Controlled knowledge updates: corrections create NEW versions/chunks and
explicit revision links; prior records are never overwritten or deleted.
Status transitions are restricted; conflicts are surfaced, never auto-resolved.
The memory specialist agent calls THIS service — never SQL directly.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from pydantic import BaseModel, Field
from supabase import Client

from mnemos.contracts.knowledge import RevisionStatus
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.errors import Conflict, NotFound, ValidationFailure
from mnemos.integrations.embeddings import Embedder, get_embedder
from mnemos.logging import get_logger
from mnemos.services.chunking import CHUNKING_METHOD, ChunkingConfig, chunk_text

_logger = get_logger("mnemos.memory")

# Permitted status transitions (A.4). Anything else is rejected.
_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "current": {"old", "superseded", "disputed"},
    "old": {"current", "superseded"},
    "disputed": {"current", "superseded"},
    "superseded": set(),  # terminal: history is immutable
}


class CorrectionRequest(BaseModel):
    chunk_id: str
    corrected_text: str = Field(min_length=1, max_length=100_000)
    reason: str = Field(default="", max_length=1000)


class CorrectionResult(BaseModel):
    old_chunk_id: str
    new_chunk_id: str
    new_version_id: str
    relation: str
    status: str


class ConflictResolution(BaseModel):
    conflict_id: str
    decision: str = Field(pattern="^(resolved|dismissed)$")
    note: str = Field(default="", max_length=1000)


class MemoryService:
    def __init__(
        self, client: Client, knowledge: KnowledgeRepository, embedder: Embedder | None = None
    ) -> None:
        self._client = client
        self._knowledge = knowledge
        self._embedder = embedder or get_embedder()

    def correct_chunk(self, user_id: str, request: CorrectionRequest) -> CorrectionResult:
        """User-approved correction (A.5/A.6).

        Creates a new document version containing the corrected passage as a
        new chunk; marks the old chunk superseded with a successor link;
        records an explicit 'corrects' revision link with user origin.
        The original source file and prior versions remain untouched.
        """
        old = self._knowledge.get_chunk(request.chunk_id)
        if old is None:
            raise NotFound("Chunk not found.")
        scope = self._knowledge.chunk_scope(request.chunk_id)
        if scope is None:
            raise NotFound("Chunk not found.")
        source_id, _workspace = scope
        source = self._knowledge.get_source(source_id)
        if source is None or source.owner_id != user_id:
            raise NotFound("Chunk not found.")
        if old.revision_status == "superseded":
            raise Conflict("This passage has already been superseded.")

        corrected = request.corrected_text.strip()
        if not corrected:
            raise ValidationFailure("The correction is empty.")
        digest = hashlib.sha256(corrected.encode("utf-8")).hexdigest()

        versions = self._knowledge.list_versions(source_id)
        next_number = max(v.version_number for v in versions) + 1
        new_version_id = str(uuid.uuid4())
        self._knowledge.create_version(
            {
                "id": new_version_id,
                "source_id": source_id,
                "version_number": next_number,
                "content_hash": digest,
                "extracted_text": corrected,
                "extraction_meta": {
                    "parser": "user-correction",
                    "corrects_chunk": request.chunk_id,
                },
                "created_by": user_id,
            }
        )
        drafts = chunk_text(corrected, config=ChunkingConfig())
        if not drafts:
            raise ValidationFailure("The correction produced no content.")
        new_chunks = self._knowledge.insert_chunks(new_version_id, drafts, CHUNKING_METHOD)
        successor = new_chunks[0]
        vectors = self._embedder.embed([c.content for c in new_chunks])
        self._knowledge.insert_embeddings(
            [c.id for c in new_chunks],
            vectors,
            self._embedder.model_id,
            "",
            self._embedder.dimensions,
        )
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
        # Mark the prior version superseded by the new one (structural).
        self._client.table("document_version").update({"superseded_by": new_version_id}).eq(
            "id", old.document_version_id
        ).execute()
        _logger.info("Correction applied: chunk %s -> %s", old.id, successor.id)
        return CorrectionResult(
            old_chunk_id=old.id,
            new_chunk_id=successor.id,
            new_version_id=new_version_id,
            relation="corrects",
            status="superseded",
        )

    def set_status(self, user_id: str, chunk_id: str, new_status: RevisionStatus) -> None:
        """Restricted status transition (A.4); supersession requires a link."""
        chunk = self._knowledge.get_chunk(chunk_id)
        if chunk is None:
            raise NotFound("Chunk not found.")
        scope = self._knowledge.chunk_scope(chunk_id)
        if scope is None:
            raise NotFound("Chunk not found.")
        source = self._knowledge.get_source(scope[0])
        if source is None or source.owner_id != user_id:
            raise NotFound("Chunk not found.")
        allowed = _ALLOWED_TRANSITIONS.get(chunk.revision_status, set())
        if new_status not in allowed:
            raise ValidationFailure(
                f"Transition {chunk.revision_status} -> {new_status} is not permitted."
            )
        if new_status == "superseded":
            raise ValidationFailure(
                "Supersession requires a successor; use the correction workflow."
            )
        self._knowledge.update_chunk_status(chunk_id, new_status)

    def history(self, user_id: str, chunk_id: str) -> list[dict[str, Any]]:
        """Ordered revision chain for a passage (FR-054, A.10)."""
        chunk = self._knowledge.get_chunk(chunk_id)
        if chunk is None:
            raise NotFound("Chunk not found.")
        scope = self._knowledge.chunk_scope(chunk_id)
        if scope is None:
            raise NotFound("Chunk not found.")
        source = self._knowledge.get_source(scope[0])
        if source is None or source.owner_id != user_id:
            raise NotFound("Chunk not found.")
        links = (
            self._client.table("revision_link")
            .select("*")
            .or_(f"from_chunk.eq.{chunk_id},to_chunk.eq.{chunk_id}")
            .order("created_at")
            .execute()
        )
        chain: list[dict[str, Any]] = [{"chunk": chunk.model_dump(mode="json"), "links": []}]
        for link in links.data:
            if isinstance(link, dict):
                chain[0]["links"].append(link)
        # Include successor content when superseded.
        if chunk.superseded_by_chunk:
            successor = self._knowledge.get_chunk(chunk.superseded_by_chunk)
            if successor is not None:
                chain.append({"chunk": successor.model_dump(mode="json"), "links": []})
        return chain

    def list_conflicts(self, user_id: str, workspace_id: str) -> list[dict[str, Any]]:
        result = (
            self._client.table("conflict")
            .select("*")
            .eq("workspace_id", workspace_id)
            .order("created_at", desc=True)
            .execute()
        )
        return [dict(r) for r in result.data if isinstance(r, dict)]

    def resolve_conflict(self, user_id: str, resolution: ConflictResolution) -> None:
        """User decision only (A.9): the system never auto-picks a source."""
        result = (
            self._client.table("conflict")
            .select("id,workspace_id,status")
            .eq("id", resolution.conflict_id)
            .limit(1)
            .execute()
        )
        if not result.data:
            raise NotFound("Conflict not found.")
        row = result.data[0]
        if not isinstance(row, dict):
            raise NotFound("Conflict not found.")
        if row.get("status") in ("resolved", "dismissed"):
            raise Conflict("This conflict has already been decided.")
        self._client.table("conflict").update(
            {
                "status": resolution.decision,
                "resolution_note": resolution.note,
                "resolved_by": user_id,
            }
        ).eq("id", resolution.conflict_id).execute()

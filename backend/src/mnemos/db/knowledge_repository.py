"""Knowledge repository: sources, versions, chunks, embeddings (Phase 2).

All access via the user's JWT (RLS-enforced). The ingestion service owns the
lifecycle; this repository owns persistence mechanics and error translation.
No agent ever receives this object — agents call services only.
"""

from __future__ import annotations

from typing import Any

from postgrest.exceptions import APIError
from postgrest.types import CountMethod
from supabase import Client

from mnemos.contracts.knowledge import (
    ChunkRecord,
    DocumentVersionRecord,
    SourceRecord,
)
from mnemos.errors import Conflict, DomainError
from mnemos.logging import get_logger
from mnemos.services.chunking import ChunkDraft

_logger = get_logger("mnemos.db.knowledge")


def _translate(exc: APIError, context: str) -> DomainError:
    code = str(exc.code or "")
    if code == "23505":
        return Conflict("This content already exists in the workspace.")
    _logger.warning("Database error in %s (code=%s)", context, code)
    return DomainError("A database operation failed.")


class KnowledgeRepository:
    def __init__(self, client: Client) -> None:
        self._client = client

    # --- sources ---

    def find_source_by_hash(self, workspace_id: str, content_hash: str) -> SourceRecord | None:
        try:
            result = (
                self._client.table("source")
                .select("*")
                .eq("workspace_id", workspace_id)
                .eq("content_hash", content_hash)
                .limit(1)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "source.find_by_hash") from exc
        return SourceRecord.model_validate(result.data[0]) if result.data else None

    def create_source(self, payload: dict[str, Any]) -> SourceRecord:
        try:
            result = self._client.table("source").insert(payload).execute()
        except APIError as exc:
            raise _translate(exc, "source.create") from exc
        return SourceRecord.model_validate(result.data[0])

    def get_source(self, source_id: str) -> SourceRecord | None:
        try:
            result = self._client.table("source").select("*").eq("id", source_id).limit(1).execute()
        except APIError as exc:
            raise _translate(exc, "source.get") from exc
        return SourceRecord.model_validate(result.data[0]) if result.data else None

    def list_sources(self, workspace_id: str) -> list[SourceRecord]:
        try:
            result = (
                self._client.table("source")
                .select("*")
                .eq("workspace_id", workspace_id)
                .order("submitted_at", desc=True)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "source.list") from exc
        return [SourceRecord.model_validate(row) for row in result.data]

    def update_source(self, source_id: str, changes: dict[str, Any]) -> SourceRecord | None:
        try:
            result = self._client.table("source").update(changes).eq("id", source_id).execute()
        except APIError as exc:
            raise _translate(exc, "source.update") from exc
        return SourceRecord.model_validate(result.data[0]) if result.data else None

    def delete_source(self, source_id: str) -> bool:
        try:
            result = self._client.table("source").delete().eq("id", source_id).execute()
        except APIError as exc:
            raise _translate(exc, "source.delete") from exc
        return bool(result.data)

    # --- versions ---

    def create_version(self, payload: dict[str, Any]) -> DocumentVersionRecord:
        try:
            result = self._client.table("document_version").insert(payload).execute()
        except APIError as exc:
            raise _translate(exc, "version.create") from exc
        return DocumentVersionRecord.model_validate(result.data[0])

    def list_versions(self, source_id: str) -> list[DocumentVersionRecord]:
        try:
            result = (
                self._client.table("document_version")
                .select(
                    "id,source_id,version_number,content_hash,storage_path,"
                    "extraction_meta,created_at,superseded_by"
                )
                .eq("source_id", source_id)
                .order("version_number")
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "version.list") from exc
        return [DocumentVersionRecord.model_validate(row) for row in result.data]

    def get_version_text(self, version_id: str) -> str | None:
        try:
            result = (
                self._client.table("document_version")
                .select("extracted_text")
                .eq("id", version_id)
                .limit(1)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "version.text") from exc
        if not result.data:
            return None
        row = result.data[0]
        if not isinstance(row, dict):
            return None
        text = row.get("extracted_text")
        return str(text) if isinstance(text, str) else None

    # --- chunks & embeddings ---

    def insert_chunks(
        self, version_id: str, drafts: list[ChunkDraft], method: str
    ) -> list[ChunkRecord]:
        if not drafts:
            return []
        rows = [
            {
                "document_version_id": version_id,
                "ordinal": d.ordinal,
                "content": d.content,
                "content_hash": d.content_hash,
                "start_offset": d.start_offset,
                "end_offset": d.end_offset,
                "page_label": d.page_label,
                "section_label": d.section_label,
                "char_length": len(d.content),
                "chunking_method": method,
            }
            for d in drafts
        ]
        try:
            result = self._client.table("chunk").insert(rows).execute()
        except APIError as exc:
            raise _translate(exc, "chunk.insert") from exc
        return [ChunkRecord.model_validate(row) for row in result.data]

    def list_chunks(self, version_id: str) -> list[ChunkRecord]:
        try:
            result = (
                self._client.table("chunk")
                .select("*")
                .eq("document_version_id", version_id)
                .order("ordinal")
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "chunk.list") from exc
        return [ChunkRecord.model_validate(row) for row in result.data]

    def count_chunks(self, source_id: str) -> int:
        versions = self.list_versions(source_id)
        if not versions:
            return 0
        try:
            result = (
                self._client.table("chunk")
                .select("id", count=CountMethod.exact)
                .in_("document_version_id", [v.id for v in versions])
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "chunk.count") from exc
        return int(result.count or 0)

    def insert_embeddings(
        self,
        chunk_ids: list[str],
        vectors: list[list[float]],
        model_id: str,
        model_version: str,
        dimensions: int,
    ) -> None:
        rows = [
            {
                "chunk_id": chunk_id,
                "model_id": model_id,
                "model_version": model_version,
                "dimensions": dimensions,
                "vector": vector,
            }
            for chunk_id, vector in zip(chunk_ids, vectors, strict=True)
        ]
        try:
            # upsert on chunk_id: retries never duplicate embeddings (C.6).
            self._client.table("embedding").upsert(rows, on_conflict="chunk_id").execute()
        except APIError as exc:
            raise _translate(exc, "embedding.insert") from exc

    def get_chunk(self, chunk_id: str) -> ChunkRecord | None:
        try:
            result = self._client.table("chunk").select("*").eq("id", chunk_id).limit(1).execute()
        except APIError as exc:
            raise _translate(exc, "chunk.get") from exc
        return ChunkRecord.model_validate(result.data[0]) if result.data else None

    def chunk_scope(self, chunk_id: str) -> tuple[str, str] | None:
        """Resolve (source_id, workspace_id) for a chunk; None if not visible."""
        try:
            result = (
                self._client.table("chunk")
                .select("document_version(source_id,source(workspace_id))")
                .eq("id", chunk_id)
                .limit(1)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "chunk.scope") from exc
        if not result.data or not isinstance(result.data[0], dict):
            return None
        version = result.data[0].get("document_version")
        if not isinstance(version, dict):
            return None
        source = version.get("source")
        if not isinstance(source, dict):
            return None
        source_id = version.get("source_id")
        workspace_id = source.get("workspace_id")
        if not isinstance(source_id, str) or not isinstance(workspace_id, str):
            return None
        return source_id, workspace_id

    def update_chunk_status(
        self, chunk_id: str, status: str, successor_id: str | None = None
    ) -> None:
        changes: dict[str, Any] = {"revision_status": status}
        if successor_id is not None:
            changes["superseded_by_chunk"] = successor_id
        try:
            self._client.table("chunk").update(changes).eq("id", chunk_id).execute()
        except APIError as exc:
            raise _translate(exc, "chunk.status") from exc

    # --- read APIs for memory / traces / usage (Stage 1) ---

    def list_revisions(self, workspace_id: str) -> list[dict[str, Any]]:
        """Revision links visible within a workspace (RLS filters rows)."""
        try:
            result = (
                self._client.table("revision_link")
                .select(
                    "*,chunk!revision_link_from_chunk_fkey(document_version(source_id,source(workspace_id,title)))"
                )
                .order("created_at", desc=True)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "revision.list") from exc
        rows: list[dict[str, Any]] = []
        for row in result.data:
            if not isinstance(row, dict):
                continue
            chunk = row.get("chunk")
            workspace = None
            if isinstance(chunk, dict):
                version = chunk.get("document_version")
                if isinstance(version, dict):
                    source = version.get("source")
                    if isinstance(source, dict):
                        workspace = source.get("workspace_id")
            if workspace == workspace_id:
                rows.append(row)
        return rows

    def list_chunks_for_workspace(self, workspace_id: str) -> list[ChunkRecord]:
        try:
            versions = (
                self._client.table("document_version")
                .select("id,source!inner(workspace_id)")
                .eq("source.workspace_id", workspace_id)
                .execute()
            )
            version_ids = [v["id"] for v in versions.data if isinstance(v, dict)]
            if not version_ids:
                return []
            result = (
                self._client.table("chunk")
                .select("*")
                .in_("document_version_id", version_ids)
                .order("capture_ts", desc=True)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "chunk.list_workspace") from exc
        return [ChunkRecord.model_validate(r) for r in result.data]

    def get_interaction(self, interaction_id: str) -> dict[str, Any] | None:
        try:
            result = (
                self._client.table("interaction")
                .select("*")
                .eq("id", interaction_id)
                .limit(1)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "interaction.get") from exc
        if not result.data or not isinstance(result.data[0], dict):
            return None
        return dict(result.data[0])

    def list_steps(self, interaction_id: str) -> list[dict[str, Any]]:
        try:
            result = (
                self._client.table("step")
                .select("*")
                .eq("interaction_id", interaction_id)
                .order("ordinal")
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "step.list") from exc
        return [dict(r) for r in result.data if isinstance(r, dict)]

    def usage_summary(self, workspace_id: str) -> dict[str, Any]:
        """Aggregate actual recorded model usage for a workspace (no invented cost)."""
        try:
            interactions = (
                self._client.table("interaction")
                .select("id")
                .eq("workspace_id", workspace_id)
                .execute()
            )
            ids = [i["id"] for i in interactions.data if isinstance(i, dict)]
            if not ids:
                return {
                    "requests": 0,
                    "model_calls": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "by_model": {},
                }
            steps = (
                self._client.table("step")
                .select("model_id,usage")
                .in_("interaction_id", ids)
                .execute()
            )
        except APIError as exc:
            raise _translate(exc, "usage.summary") from exc
        by_model: dict[str, dict[str, int]] = {}
        calls = prompt = completion = 0
        for step in steps.data:
            if not isinstance(step, dict):
                continue
            model = step.get("model_id")
            if not isinstance(model, str) or not model:
                continue
            calls += 1
            usage = step.get("usage")
            p = c = 0
            if isinstance(usage, dict):
                p = int(usage.get("prompt_tokens", 0))
                c = int(usage.get("completion_tokens", 0))
            prompt += p
            completion += c
            entry = by_model.setdefault(
                model, {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
            )
            entry["calls"] += 1
            entry["prompt_tokens"] += p
            entry["completion_tokens"] += c
        return {
            "requests": len(ids),
            "model_calls": calls,
            "prompt_tokens": prompt,
            "completion_tokens": completion,
            "by_model": by_model,
        }

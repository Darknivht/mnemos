"""Knowledge domain contracts (Phase 2A+).

The evidence reference is the unit of currency between components
(blueprint §5.3): a stable identifier resolving to an exact chunk in an
exact document version. It survives ingestion → retrieval → generation →
verification → display unchanged (cross-phase requirement 2).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SourceType = Literal["document", "note"]
ProcessingStatus = Literal[
    "pending", "extracting", "extracted", "chunking", "indexing", "ready", "failed"
]
RevisionStatus = Literal["current", "old", "superseded", "disputed"]


class SourceLocation(BaseModel):
    """Source-specific location. Unavailable fields are honestly null (A.3)."""

    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)
    page_label: str | None = None
    section_label: str | None = None


class EvidenceReference(BaseModel):
    """Stable evidence identity (blueprint §5.3). Never a copy of text."""

    chunk_id: str
    source_id: str
    document_version_id: str
    workspace_id: str
    version_number: int
    ordinal: int
    source_title: str
    location: SourceLocation
    capture_ts: datetime
    revision_status_at_retrieval: RevisionStatus


class SourceRecord(BaseModel):
    id: str
    workspace_id: str
    owner_id: str
    source_type: SourceType
    title: str
    original_filename: str | None = None
    media_type: str | None = None
    byte_size: int | None = None
    content_hash: str | None = None
    storage_path: str | None = None
    processing_status: ProcessingStatus
    processing_error: str | None = None
    processing_config: dict[str, object] = Field(default_factory=dict)
    created_at: datetime
    submitted_at: datetime
    updated_at: datetime


class DocumentVersionRecord(BaseModel):
    id: str
    source_id: str
    version_number: int
    content_hash: str
    storage_path: str | None = None
    extraction_meta: dict[str, object] = Field(default_factory=dict)
    created_at: datetime
    superseded_by: str | None = None


class ChunkRecord(BaseModel):
    id: str
    document_version_id: str
    ordinal: int
    content: str
    content_hash: str
    start_offset: int
    end_offset: int
    page_label: str | None = None
    section_label: str | None = None
    char_length: int
    capture_ts: datetime
    revision_status: RevisionStatus
    superseded_by_chunk: str | None = None
    chunking_method: str


class SourceList(BaseModel):
    sources: list[SourceRecord]


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=500_000)


class SourceDetail(BaseModel):
    source: SourceRecord
    versions: list[DocumentVersionRecord]
    chunk_count: int

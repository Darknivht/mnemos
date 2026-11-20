/** Knowledge API types — mirror of backend contracts/knowledge.py. */

export type SourceType = "document" | "note";
export type ProcessingStatus =
  "pending" | "extracting" | "extracted" | "chunking" | "indexing" | "ready" | "failed";
export type RevisionStatus = "current" | "old" | "superseded" | "disputed";

export interface SourceRecord {
  id: string;
  workspace_id: string;
  owner_id: string;
  source_type: SourceType;
  title: string;
  original_filename: string | null;
  media_type: string | null;
  byte_size: number | null;
  content_hash: string | null;
  storage_path: string | null;
  processing_status: ProcessingStatus;
  processing_error: string | null;
  processing_config: Record<string, unknown>;
  created_at: string;
  submitted_at: string;
  updated_at: string;
}

export interface DocumentVersionRecord {
  id: string;
  source_id: string;
  version_number: number;
  content_hash: string;
  storage_path: string | null;
  extraction_meta: Record<string, unknown>;
  created_at: string;
  superseded_by: string | null;
}

export interface SourceDetail {
  source: SourceRecord;
  versions: DocumentVersionRecord[];
  chunk_count: number;
}

export interface SourceList {
  sources: SourceRecord[];
}

export interface SourceLocation {
  start_offset: number;
  end_offset: number;
  page_label: string | null;
  section_label: string | null;
}

export interface EvidenceReference {
  chunk_id: string;
  source_id: string;
  document_version_id: string;
  workspace_id: string;
  version_number: number;
  ordinal: number;
  source_title: string;
  location: SourceLocation;
  capture_ts: string;
  revision_status_at_retrieval: RevisionStatus;
}

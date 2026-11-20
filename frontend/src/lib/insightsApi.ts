/** Insights API client: traces, memory, usage, retrieval (Stage 3). */
import { ApiClient } from "./api";
import type { EvidenceReference, RevisionStatus } from "./knowledgeContracts";

export interface TraceStep {
  id: string;
  ordinal: number;
  component: string;
  operation: string;
  status: "ok" | "error" | "skipped";
  model_id: string | null;
  usage: Record<string, unknown> | null;
  error_code: string | null;
  duration_ms: number | null;
}

export interface TraceResponse {
  interaction: {
    id: string;
    request_type: string;
    status: string;
    created_at: string;
    duration_ms: number | null;
  };
  steps: TraceStep[];
}

export interface MemoryChunk {
  id: string;
  document_version_id: string;
  ordinal: number;
  content: string;
  start_offset: number;
  end_offset: number;
  page_label: string | null;
  revision_status: RevisionStatus;
  superseded_by_chunk: string | null;
  capture_ts: string;
}

export interface MemoryList {
  chunks: MemoryChunk[];
  revisions: Record<string, unknown>[];
}

export interface UsageSummary {
  requests: number;
  model_calls: number;
  prompt_tokens: number;
  completion_tokens: number;
  by_model: Record<string, { calls: number; prompt_tokens: number; completion_tokens: number }>;
}

export interface RetrievedPassage {
  evidence: EvidenceReference;
  content: string;
  score_semantic: number | null;
  score_lexical: number | null;
  combined_rank: number;
}

export interface RetrievalResponse {
  results: RetrievedPassage[];
  searched: { chunks_considered: number; relevance_floor: number; strategy: string };
  empty_reason: string | null;
}

export class InsightsApi {
  constructor(
    private readonly client: ApiClient,
    private readonly token: string,
  ) {}

  trace(interactionId: string): Promise<TraceResponse> {
    return this.client.request<TraceResponse>(`/api/v1/interactions/${interactionId}`, {
      authToken: this.token,
    });
  }

  memory(workspaceId: string): Promise<MemoryList> {
    return this.client.request<MemoryList>(`/api/v1/workspaces/${workspaceId}/memory`, {
      authToken: this.token,
    });
  }

  usage(workspaceId: string): Promise<UsageSummary> {
    return this.client.request<UsageSummary>(`/api/v1/workspaces/${workspaceId}/usage`, {
      authToken: this.token,
    });
  }

  retrieve(
    workspaceId: string,
    query: string,
    includeSuperseded = false,
  ): Promise<RetrievalResponse> {
    return this.client.request<RetrievalResponse>(`/api/v1/workspaces/${workspaceId}/retrieve`, {
      method: "POST",
      body: {
        workspace_id: workspaceId,
        query,
        limit: 8,
        filters: { include_superseded: includeSuperseded },
      },
      authToken: this.token,
      timeoutMs: 30_000,
    });
  }
}

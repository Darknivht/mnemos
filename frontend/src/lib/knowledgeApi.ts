/**
 * Knowledge API client (Phase 2B). Uploads use multipart FormData; the
 * ApiClient's JSON path is bypassed deliberately for file bodies while
 * keeping the same error normalization and auth handling.
 */
import { ApiClient, ApiError } from "./api";
import type { SourceDetail, SourceList, SourceRecord } from "./knowledgeContracts";

export class KnowledgeApi {
  constructor(
    private readonly client: ApiClient,
    private readonly token: string,
  ) {}

  list(workspaceId: string): Promise<SourceList> {
    return this.client.request<SourceList>(`/api/v1/workspaces/${workspaceId}/sources`, {
      authToken: this.token,
    });
  }

  createNote(workspaceId: string, title: string, content: string): Promise<SourceRecord> {
    return this.client.request<SourceRecord>(`/api/v1/workspaces/${workspaceId}/sources/notes`, {
      method: "POST",
      body: { title, content },
      authToken: this.token,
      // Ingestion embeds locally; the first call loads the model (cold start).
      timeoutMs: 120_000,
    });
  }

  detail(sourceId: string): Promise<SourceDetail> {
    return this.client.request<SourceDetail>(`/api/v1/sources/${sourceId}`, {
      authToken: this.token,
    });
  }

  remove(sourceId: string): Promise<void> {
    return this.client.request<void>(`/api/v1/sources/${sourceId}`, {
      method: "DELETE",
      authToken: this.token,
    });
  }

  async upload(workspaceId: string, file: File): Promise<SourceRecord> {
    const form = new FormData();
    form.append("file", file);
    form.append("media_type", file.type || "");
    // Use the client's configured base origin (VITE_API_BASE_PATH): a bare
    // relative path would hit the static frontend host and be answered by the
    // SPA rewrite with index.html (HTTP 200), silently losing the upload.
    const response = await fetch(
      this.client.url(`/api/v1/workspaces/${workspaceId}/sources/upload`),
      {
        method: "POST",
        headers: { Authorization: `Bearer ${this.token}`, Accept: "application/json" },
        body: form,
      },
    );
    const requestId = response.headers.get("X-Request-ID") ?? "-";
    const text = await response.text();
    let payload: unknown;
    try {
      payload = text ? JSON.parse(text) : null;
    } catch {
      payload = null;
    }
    if (!response.ok) {
      const envelope = payload as { error?: { code?: string; message?: string } } | null;
      throw new ApiError(
        response.status,
        envelope?.error?.code ?? "http_error",
        envelope?.error?.message ?? `Upload failed with HTTP ${response.status}.`,
        requestId,
      );
    }
    return payload as SourceRecord;
  }
}

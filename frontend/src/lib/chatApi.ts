/** Chat, conversation and memory API client (Phase 3/4). */
import { ApiClient } from "./api";
import type {
  AskResponse,
  ConflictRecord,
  ConversationDetail,
  ConversationList,
  CorrectionResult,
} from "./chatContracts";

export class ChatApi {
  constructor(
    private readonly client: ApiClient,
    private readonly token: string,
  ) {}

  ask(
    workspaceId: string,
    question: string,
    options: {
      conversationId?: string;
      mode?: "orchestrated" | "direct";
      agentId?: "retrieval" | "memory" | "verification";
      baseline?: boolean;
    } = {},
  ): Promise<AskResponse> {
    return this.client.request<AskResponse>(`/api/v1/workspaces/${workspaceId}/ask`, {
      method: "POST",
      body: {
        question,
        conversation_id: options.conversationId ?? null,
        mode: options.mode ?? "orchestrated",
        agent_id: options.agentId ?? null,
        baseline: options.baseline ?? false,
      },
      authToken: this.token,
      timeoutMs: 120_000,
    });
  }

  listConversations(workspaceId: string): Promise<ConversationList> {
    return this.client.request<ConversationList>(
      `/api/v1/workspaces/${workspaceId}/conversations`,
      { authToken: this.token },
    );
  }

  getConversation(workspaceId: string, conversationId: string): Promise<ConversationDetail> {
    return this.client.request<ConversationDetail>(
      `/api/v1/workspaces/${workspaceId}/conversations/${conversationId}`,
      { authToken: this.token },
    );
  }

  createConversation(
    workspaceId: string,
    mode: "orchestrated" | "direct",
    agentId?: "retrieval" | "memory" | "verification",
  ): Promise<ConversationDetail> {
    return this.client.request<ConversationDetail>(
      `/api/v1/workspaces/${workspaceId}/conversations`,
      {
        method: "POST",
        body: { workspace_id: workspaceId, mode, agent_id: agentId ?? null },
        authToken: this.token,
      },
    );
  }

  deleteConversation(workspaceId: string, conversationId: string): Promise<void> {
    return this.client.request<void>(
      `/api/v1/workspaces/${workspaceId}/conversations/${conversationId}`,
      { method: "DELETE", authToken: this.token },
    );
  }

  correctChunk(chunkId: string, correctedText: string, reason: string): Promise<CorrectionResult> {
    return this.client.request<CorrectionResult>(`/api/v1/chunks/${chunkId}/correction`, {
      method: "POST",
      body: { chunk_id: chunkId, corrected_text: correctedText, reason },
      authToken: this.token,
      // Corrections re-embed the new passage locally; allow for model load.
      timeoutMs: 120_000,
    });
  }

  chunkHistory(chunkId: string): Promise<unknown[]> {
    return this.client.request<unknown[]>(`/api/v1/chunks/${chunkId}/history`, {
      authToken: this.token,
    });
  }

  listConflicts(workspaceId: string): Promise<ConflictRecord[]> {
    return this.client.request<ConflictRecord[]>(`/api/v1/workspaces/${workspaceId}/conflicts`, {
      authToken: this.token,
    });
  }

  resolveConflict(
    conflictId: string,
    decision: "resolved" | "dismissed",
    note: string,
  ): Promise<void> {
    return this.client.request<void>(`/api/v1/conflicts/${conflictId}/resolution`, {
      method: "POST",
      body: { conflict_id: conflictId, decision, note },
      authToken: this.token,
    });
  }
}

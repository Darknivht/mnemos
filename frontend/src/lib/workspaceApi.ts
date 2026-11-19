/**
 * Workspace API calls (Phase 1B). All requests carry the verified Supabase
 * access token; the backend re-verifies it — the frontend token is never
 * treated as proof of identity by the server.
 */
import { ApiClient } from "./api";
import type {
  MeResponse,
  Workspace,
  WorkspaceCreate,
  WorkspaceList,
  WorkspaceUpdate,
} from "./contracts";

export class WorkspaceApi {
  constructor(
    private readonly client: ApiClient,
    private readonly token: string,
  ) {}

  me(): Promise<MeResponse> {
    return this.client.request<MeResponse>("/api/v1/me", { authToken: this.token });
  }

  list(): Promise<WorkspaceList> {
    return this.client.request<WorkspaceList>("/api/v1/workspaces", { authToken: this.token });
  }

  create(data: WorkspaceCreate): Promise<Workspace> {
    return this.client.request<Workspace>("/api/v1/workspaces", {
      method: "POST",
      body: data,
      authToken: this.token,
    });
  }

  update(id: string, data: WorkspaceUpdate): Promise<Workspace> {
    return this.client.request<Workspace>(`/api/v1/workspaces/${id}`, {
      method: "PATCH",
      body: data,
      authToken: this.token,
    });
  }

  remove(id: string): Promise<void> {
    return this.client.request<void>(`/api/v1/workspaces/${id}`, {
      method: "DELETE",
      authToken: this.token,
    });
  }
}

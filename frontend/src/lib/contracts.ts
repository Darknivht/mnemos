/**
 * Typed API contracts — mirror of backend Pydantic models
 * (backend/src/mnemos/contracts/). Keep in sync; drift is a defect.
 */

export interface HealthResponse {
  status: "ok";
  app: "mnemos-backend";
  version: string;
  environment: string;
  integrations: Record<string, "configured" | "not_configured">;
}

export interface MetaResponse {
  app: "mnemos-backend";
  api_version: "v1";
  version: string;
}

export interface ErrorDetail {
  field: string;
  problem: string;
}

export interface ErrorEnvelope {
  error: {
    code: string;
    message: string;
    request_id: string;
    details?: ErrorDetail[];
  };
}

// --- Phase 1B: identity and workspaces (mirror of contracts/workspace.py) ---

export interface Profile {
  id: string;
  display_name: string;
  created_at: string;
  updated_at: string;
}

export interface MeResponse {
  user_id: string;
  email: string | null;
  profile: Profile | null;
}

export interface Workspace {
  id: string;
  owner_id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
}

export interface WorkspaceList {
  workspaces: Workspace[];
}

export interface WorkspaceCreate {
  name: string;
  description?: string;
}

export interface WorkspaceUpdate {
  name?: string;
  description?: string;
}

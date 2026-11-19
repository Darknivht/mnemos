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

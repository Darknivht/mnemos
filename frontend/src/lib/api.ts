/**
 * Backend API client (Phase 0: health only).
 * All product API calls will live here or in resource-specific modules,
 * always through the configured base path — never hardcoded origins.
 */

export interface HealthResponse {
  status: "ok";
  app: "mnemos-backend";
  version: string;
  environment: string;
  integrations: Record<string, "configured" | "not_configured">;
}

export async function fetchHealth(basePath: string): Promise<HealthResponse> {
  const response = await fetch(`${basePath}/health`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Health check failed with HTTP ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}

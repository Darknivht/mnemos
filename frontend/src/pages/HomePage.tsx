/**
 * Home / system status (Phase 1A).
 *
 * Real integration check: queries the backend /health and /api/v1/meta
 * through the centralized client and reports actual results. The full
 * product home dashboard arrives in Phase 1C.
 */
import { useCallback, useEffect, useState } from "react";

import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { config, isSupabaseConfigured } from "../config";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import type { HealthResponse, MetaResponse } from "../lib/contracts";

const client = new ApiClient(config.apiBasePath);

interface StatusData {
  health: HealthResponse;
  meta: MetaResponse;
}

export default function HomePage() {
  const [state, setState] = useState<AsyncState<StatusData>>(loading);

  // Async-only updates: safe to call from an effect (no synchronous setState).
  const load = useCallback(() => {
    Promise.all([
      client.request<HealthResponse>("/health"),
      client.request<MetaResponse>("/api/v1/meta"),
    ])
      .then(([health, meta]) => setState({ kind: "ready", data: { health, meta } }))
      .catch((err: unknown) => setState(toErrorState(err)));
  }, []);

  const retry = useCallback(() => {
    setState(loading);
    load();
  }, [load]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <>
      <PageHeader
        title="MNEMOS"
        description="Provenance-aware personal knowledge management and memory system. Phase 1 establishes the application foundation — no knowledge-engine features are implemented yet."
      />

      <section aria-labelledby="status-heading">
        <h2 id="status-heading">System status</h2>
        {state.kind === "loading" && <Spinner label="Checking backend…" />}
        {state.kind === "error" && (
          <ErrorState message={state.message} code={state.code} onRetry={retry} />
        )}
        {state.kind === "ready" && (
          <ul>
            <li>
              Backend: reachable — v{state.data.health.version} ({state.data.health.environment})
            </li>
            <li>API: {state.data.meta.api_version} contract confirmed</li>
            <li>
              Supabase (frontend config):{" "}
              {isSupabaseConfigured(config) ? (
                <Badge tone="success">configured</Badge>
              ) : (
                <Badge tone="neutral">not configured</Badge>
              )}
            </li>
            {Object.entries(state.data.health.integrations).map(([name, status]) => (
              <li key={name}>
                {name} (backend):{" "}
                <Badge tone={status === "configured" ? "success" : "neutral"}>
                  {status.replace("_", " ")}
                </Badge>
              </li>
            ))}
          </ul>
        )}
        {state.kind === "ready" && (
          <Button variant="secondary" onClick={retry}>
            Re-check
          </Button>
        )}
      </section>
    </>
  );
}

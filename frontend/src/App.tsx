/**
 * Phase 0 status page.
 *
 * This is a foundation diagnostic, NOT the product UI. It reports whether
 * the backend is reachable and whether integrations are configured.
 * Product screens (chat, ingestion, evidence inspection) arrive in later
 * phases and will replace this page.
 */
import { useEffect, useState } from "react";

import { config, isSupabaseConfigured } from "./config";
import { fetchHealth, type HealthResponse } from "./lib/api";

type HealthState =
  { kind: "loading" } | { kind: "ok"; health: HealthResponse } | { kind: "error"; message: string };

export default function App() {
  const [health, setHealth] = useState<HealthState>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    fetchHealth(config.apiBasePath)
      .then((h) => {
        if (!cancelled) setHealth({ kind: "ok", health: h });
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setHealth({
            kind: "error",
            message: err instanceof Error ? err.message : "Unknown error",
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 640, margin: "3rem auto" }}>
      <h1>MNEMOS</h1>
      <p>Provenance-aware personal knowledge management and memory system.</p>
      <p>
        <strong>Phase 0 — engineering foundation.</strong> No product features are implemented yet.
        This page verifies the development environment only.
      </p>

      <h2>Environment status</h2>
      <ul>
        <li>
          Backend: {health.kind === "loading" && "checking…"}
          {health.kind === "error" && `unreachable (${health.message})`}
          {health.kind === "ok" &&
            `reachable — v${health.health.version} (${health.health.environment})`}
        </li>
        <li>
          Supabase (frontend config):{" "}
          {isSupabaseConfigured(config) ? "configured" : "not configured"}
        </li>
        {health.kind === "ok" &&
          Object.entries(health.health.integrations).map(([name, status]) => (
            <li key={name}>
              {name} (backend): {status.replace("_", " ")}
            </li>
          ))}
      </ul>
    </main>
  );
}

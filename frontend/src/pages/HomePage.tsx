/**
 * Home (Phase 1C): product identity, real entry points, honest empty states
 * and a live system-status check. No fabricated activity or metrics.
 */
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../app/auth";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { config, isSupabaseConfigured } from "../config";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import type { HealthResponse, MetaResponse } from "../lib/contracts";
import styles from "./HomePage.module.css";

const client = new ApiClient(config.apiBasePath);

interface StatusData {
  health: HealthResponse;
  meta: MetaResponse;
}

export default function HomePage() {
  const { status: authStatus, session } = useAuth();
  const [state, setState] = useState<AsyncState<StatusData>>(loading);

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

  const displayName =
    session?.user.user_metadata &&
    typeof (session.user.user_metadata as { display_name?: unknown }).display_name === "string"
      ? (session.user.user_metadata as { display_name: string }).display_name
      : null;

  return (
    <>
      <div className={styles.hero}>
        <h1 className={styles.heroTitle}>
          {authStatus === "signed_in" && displayName ? `Welcome, ${displayName}` : "MNEMOS"}
        </h1>
        <p className={styles.heroText}>
          A provenance-aware personal knowledge workspace. Deposit your documents and notes, ask
          questions of them, and inspect the exact evidence behind every answer — with revisions
          tracked and conflicts surfaced, never hidden.
        </p>
        <p className={styles.heroText}>
          <Badge tone="warning">Phase 1 foundation</Badge> The knowledge engine is not implemented
          yet. Everything below states honestly what works today.
        </p>
      </div>

      <div className={styles.entryGrid}>
        <Link to="/workspace" className={styles.entry}>
          <h2 className={styles.entryTitle}>Knowledge Workspace</h2>
          <p className={styles.entryText}>
            Create your private workspaces today. Document submission, search and revision history
            arrive in later phases.
          </p>
        </Link>
        <Link to="/agents" className={styles.entry}>
          <h2 className={styles.entryTitle}>Agents</h2>
          <p className={styles.entryText}>
            Meet the orchestrator and the three specialists — their defined responsibilities,
            honestly labelled as planned capabilities.
          </p>
        </Link>
      </div>

      <section aria-labelledby="recent-heading" style={{ marginBottom: "var(--space-6)" }}>
        <h2 id="recent-heading">Recent conversations</h2>
        <EmptyState
          title="No conversations yet"
          description="Conversation execution arrives in Phase 3. When it does, your recent conversations will appear here — nothing is fabricated."
        />
      </section>

      <section className={styles.statusSection} aria-labelledby="status-heading">
        <h2 id="status-heading">System status</h2>
        {state.kind === "loading" && <Spinner label="Checking backend…" />}
        {state.kind === "error" && (
          <ErrorState message={state.message} code={state.code} onRetry={retry} />
        )}
        {state.kind === "ready" && (
          <>
            <ul className={styles.statusList}>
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
            <Button variant="secondary" onClick={retry}>
              Re-check
            </Button>
          </>
        )}
      </section>
    </>
  );
}

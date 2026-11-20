/**
 * Sources & Evidence (Phase 3C/4A): real conflict list with user resolution,
 * and honest guidance for evidence inspection via conversations.
 */
import { useCallback, useEffect, useState } from "react";

import { useAuth } from "../app/auth";
import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { config } from "../config";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import { ChatApi } from "../lib/chatApi";
import type { ConflictRecord } from "../lib/chatContracts";
import type { Workspace } from "../lib/contracts";
import { WorkspaceApi } from "../lib/workspaceApi";

const client = new ApiClient(config.apiBasePath);

export default function SourcesPage() {
  const { status, session } = useAuth();
  const token = session?.access_token ?? null;
  const [workspaces, setWorkspaces] = useState<AsyncState<Workspace[]>>(loading);
  const [workspaceId, setWorkspaceId] = useState("");
  const [conflicts, setConflicts] = useState<AsyncState<ConflictRecord[]>>(loading);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspaces = useCallback(() => {
    if (!token) return;
    new WorkspaceApi(client, token)
      .list()
      .then((result) => {
        setWorkspaces({ kind: "ready", data: result.workspaces });
        setWorkspaceId((current) => current || result.workspaces[0]?.id || "");
      })
      .catch((err: unknown) => setWorkspaces(toErrorState(err)));
  }, [token]);

  const loadConflicts = useCallback(() => {
    if (!token || !workspaceId) return;
    new ChatApi(client, token)
      .listConflicts(workspaceId)
      .then((records) => setConflicts({ kind: "ready", data: records }))
      .catch((err: unknown) => setConflicts(toErrorState(err)));
  }, [token, workspaceId]);

  useEffect(() => {
    if (status === "signed_in") loadWorkspaces();
  }, [status, loadWorkspaces]);

  useEffect(() => {
    if (status === "signed_in" && workspaceId) loadConflicts();
  }, [status, workspaceId, loadConflicts]);

  const resolve = async (conflictId: string, decision: "resolved" | "dismissed") => {
    if (!token) return;
    setError(null);
    try {
      await new ChatApi(client, token).resolveConflict(conflictId, decision, "User decision");
      loadConflicts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resolution failed.");
    }
  };

  return (
    <>
      <PageHeader
        title="Sources & Evidence"
        description="Every answer links to exact passages and versions. Inspect evidence from any answer in Conversations; unresolved conflicts between sources are listed here."
      />

      {status !== "signed_in" && (
        <EmptyState
          title="Sign in to view conflicts"
          description="Conflicts are private to your workspace."
        />
      )}

      {status === "signed_in" && (
        <>
          {workspaces.kind === "ready" && workspaces.data.length > 1 && (
            <select
              aria-label="Workspace"
              value={workspaceId}
              onChange={(event) => setWorkspaceId(event.target.value)}
              style={{
                minHeight: 44,
                padding: "0.5rem 0.75rem",
                borderRadius: 10,
                marginBottom: "1rem",
              }}
            >
              {workspaces.data.map((workspace) => (
                <option key={workspace.id} value={workspace.id}>
                  {workspace.name}
                </option>
              ))}
            </select>
          )}
          {error && <ErrorState message={error} />}
          <h2>Conflicts</h2>
          {conflicts.kind === "loading" && <Spinner label="Loading conflicts…" />}
          {conflicts.kind === "error" && (
            <ErrorState message={conflicts.message} onRetry={loadConflicts} />
          )}
          {conflicts.kind === "ready" && conflicts.data.length === 0 && (
            <EmptyState
              title="No conflicts recorded"
              description="When verification finds sources making incompatible claims, the conflict is reported here with both sides retained. The system never chooses a side automatically."
            />
          )}
          {conflicts.kind === "ready" &&
            conflicts.data.map((conflict) => (
              <div
                key={conflict.id}
                style={{
                  padding: "1rem",
                  border: "1px solid var(--color-border)",
                  borderRadius: 10,
                  marginBottom: "0.75rem",
                  background: "var(--color-surface)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    gap: 8,
                    flexWrap: "wrap",
                  }}
                >
                  <strong style={{ fontSize: "0.875rem" }}>{conflict.description}</strong>
                  <Badge tone={conflict.status === "unresolved" ? "warning" : "neutral"}>
                    {conflict.status.replace(/_/g, " ")}
                  </Badge>
                </div>
                <p style={{ fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
                  Detected by {conflict.detection_method} · {conflict.chunk_ids.length} passages ·{" "}
                  {new Date(conflict.created_at).toLocaleString()}
                </p>
                {conflict.status === "unresolved" && (
                  <div style={{ display: "flex", gap: 8 }}>
                    <Button
                      variant="secondary"
                      onClick={() => void resolve(conflict.id, "resolved")}
                    >
                      Mark resolved
                    </Button>
                    <Button variant="ghost" onClick={() => void resolve(conflict.id, "dismissed")}>
                      Dismiss
                    </Button>
                  </div>
                )}
                {conflict.resolution_note && (
                  <p style={{ fontSize: "0.75rem" }}>Note: {conflict.resolution_note}</p>
                )}
              </div>
            ))}
        </>
      )}
    </>
  );
}

/**
 * Knowledge Workspace (Phase 1C).
 *
 * Real integration: when signed in, loads actual workspaces from the backend
 * (RLS-scoped) and can create new ones. Signed out / unconfigured states are
 * honest. Knowledge features (documents, notes, search, revisions) are
 * structural placeholders for later phases — no fake data.
 */
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../app/auth";
import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { config } from "../config";
import { KnowledgePanel } from "../features/knowledge/KnowledgePanel";
import { RetrievalInspector } from "../features/knowledge/RetrievalInspector";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import type { Workspace } from "../lib/contracts";
import { WorkspaceApi } from "../lib/workspaceApi";
import styles from "./WorkspacePage.module.css";

const client = new ApiClient(config.apiBasePath);

export default function WorkspacePage() {
  const { status, session } = useAuth();
  const [state, setState] = useState<AsyncState<Workspace[]>>(loading);
  const [name, setName] = useState("");
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [selectedWorkspace, setSelectedWorkspace] = useState("");
  const [panelRefresh, setPanelRefresh] = useState(0);

  const token = session?.access_token ?? null;

  const load = useCallback(() => {
    if (!token) return;
    const api = new WorkspaceApi(client, token);
    api
      .list()
      .then((result) => {
        setState({ kind: "ready", data: result.workspaces });
        setSelectedWorkspace((current) => current || result.workspaces[0]?.id || "");
      })
      .catch((err: unknown) => setState(toErrorState(err)));
  }, [token]);

  useEffect(() => {
    if (status === "signed_in") load();
  }, [status, load]);

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    if (!token || !name.trim()) return;
    setCreating(true);
    setCreateError(null);
    try {
      const api = new WorkspaceApi(client, token);
      await api.create({ name: name.trim() });
      setName("");
      setState(loading);
      load();
      setPanelRefresh((k) => k + 1);
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Could not create workspace.");
    } finally {
      setCreating(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Knowledge Workspace"
        description="Your documents, notes and knowledge entries will live here, scoped to a workspace. Ingestion, search and revision features arrive in later phases."
      />

      <div className={styles.sections}>
        <section aria-labelledby="workspaces-heading">
          <h2 id="workspaces-heading">Your workspaces</h2>

          {status === "unconfigured" && (
            <EmptyState
              title="Supabase not connected"
              description="Workspaces are stored in Supabase. Connect a project (docs/SUPABASE.md) to create and load real workspaces."
            />
          )}
          {status === "signed_out" && (
            <EmptyState
              title="Sign in to see your workspaces"
              description="Workspaces are private to your account and protected by row-level security."
              action={
                <Link to="/signin">
                  <Button>Sign in</Button>
                </Link>
              }
            />
          )}
          {status === "loading" && <Spinner label="Checking session…" />}

          {status === "signed_in" && (
            <>
              <form className={styles.createForm} onSubmit={handleCreate}>
                <div className={styles.createField}>
                  <label className={styles.createLabel} htmlFor="workspace-name">
                    New workspace name
                  </label>
                  <input
                    id="workspace-name"
                    className={styles.createInput}
                    value={name}
                    maxLength={120}
                    placeholder="e.g. Semester 6 notes"
                    onChange={(event) => setName(event.target.value)}
                  />
                </div>
                <Button type="submit" disabled={creating || name.trim().length === 0}>
                  {creating ? "Creating…" : "Create workspace"}
                </Button>
              </form>
              {createError && <ErrorState message={createError} />}

              {state.kind === "loading" && <Spinner label="Loading workspaces…" />}
              {state.kind === "error" && (
                <ErrorState message={state.message} code={state.code} onRetry={load} />
              )}
              {state.kind === "ready" && state.data.length === 0 && (
                <EmptyState
                  title="No workspaces yet"
                  description="Create your first workspace above. Documents and notes will be added to it in the ingestion phase."
                />
              )}
              {state.kind === "ready" && state.data.length > 0 && (
                <ul className={styles.list}>
                  {state.data.map((workspace) => (
                    <li key={workspace.id} className={styles.item}>
                      <div>
                        <h3 className={styles.itemName}>{workspace.name}</h3>
                        <span className={styles.itemMeta}>
                          Created {new Date(workspace.created_at).toLocaleDateString()}
                        </span>
                      </div>
                      <Badge tone="neutral">empty — ingestion pending</Badge>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </section>

        <section aria-labelledby="knowledge-heading">
          <h2 id="knowledge-heading">Documents & notes</h2>
          <KnowledgePanel refreshKey={panelRefresh} />
        </section>

        {status === "signed_in" && token && selectedWorkspace && (
          <section aria-labelledby="retrieval-heading">
            <h2 id="retrieval-heading">Search your knowledge</h2>
            <RetrievalInspector workspaceId={selectedWorkspace} token={token} />
          </section>
        )}
      </div>
    </>
  );
}

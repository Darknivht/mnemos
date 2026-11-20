/**
 * Dashboard (Redesign Stage C): real data only. When signed in, loads actual
 * workspaces, recent sources, conversations and conflicts from the backend.
 * No fabricated statistics; exceptional empty states when there is no data.
 */
import { Archive, BookOpen, GitBranch, MessagesSquare, ShieldCheck } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../app/auth";
import { Reveal, Spotlight } from "../components/motion";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { config, isSupabaseConfigured } from "../config";
import { Onboarding } from "../features/onboarding/Onboarding";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import { ChatApi } from "../lib/chatApi";
import type { ConflictRecord, ConversationRecord } from "../lib/chatContracts";
import type { HealthResponse, MetaResponse, Workspace } from "../lib/contracts";
import { KnowledgeApi } from "../lib/knowledgeApi";
import type { SourceRecord } from "../lib/knowledgeContracts";
import { WorkspaceApi } from "../lib/workspaceApi";
import styles from "./HomePage.module.css";

const client = new ApiClient(config.apiBasePath);

interface StatusData {
  health: HealthResponse;
  meta: MetaResponse;
}

interface DashboardData {
  workspaces: Workspace[];
  sources: SourceRecord[];
  conversations: ConversationRecord[];
  conflicts: ConflictRecord[];
}

export default function HomePage() {
  const { status: authStatus, session } = useAuth();
  const token = session?.access_token ?? null;
  const [state, setState] = useState<AsyncState<StatusData>>(loading);
  const [data, setData] = useState<AsyncState<DashboardData>>(loading);

  const loadStatus = useCallback(() => {
    Promise.all([
      client.request<HealthResponse>("/health"),
      client.request<MetaResponse>("/api/v1/meta"),
    ])
      .then(([health, meta]) => setState({ kind: "ready", data: { health, meta } }))
      .catch((err: unknown) => setState(toErrorState(err)));
  }, []);

  const retry = useCallback(() => {
    setState(loading);
    loadStatus();
  }, [loadStatus]);

  useEffect(() => {
    loadStatus();
  }, [loadStatus]);

  const loadDashboard = useCallback(() => {
    if (!token) return;
    const workspaceApi = new WorkspaceApi(client, token);
    const knowledgeApi = new KnowledgeApi(client, token);
    const chatApi = new ChatApi(client, token);
    workspaceApi
      .list()
      .then(async (result) => {
        const workspaces = result.workspaces;
        const first = workspaces[0];
        if (!first) {
          setData({
            kind: "ready",
            data: { workspaces, sources: [], conversations: [], conflicts: [] },
          });
          return;
        }
        const [sources, conversations, conflicts] = await Promise.all([
          knowledgeApi
            .list(first.id)
            .then((r) => r.sources)
            .catch(() => []),
          chatApi
            .listConversations(first.id)
            .then((r) => r.conversations)
            .catch(() => []),
          chatApi.listConflicts(first.id).catch(() => []),
        ]);
        setData({
          kind: "ready",
          data: { workspaces, sources, conversations, conflicts },
        });
      })
      .catch((err: unknown) => setData(toErrorState(err)));
  }, [token]);

  useEffect(() => {
    if (authStatus === "signed_in") loadDashboard();
  }, [authStatus, loadDashboard]);

  const displayName =
    session?.user.user_metadata &&
    typeof (session.user.user_metadata as { display_name?: unknown }).display_name === "string"
      ? (session.user.user_metadata as { display_name: string }).display_name
      : null;

  const unresolvedConflicts =
    data.kind === "ready" ? data.data.conflicts.filter((c) => c.status === "unresolved").length : 0;

  return (
    <>
      <Reveal className={styles.hero}>
        <h1 className={styles.heroTitle}>
          {authStatus === "signed_in" && displayName
            ? `Welcome back, ${displayName}`
            : "Your knowledge workspace"}
        </h1>
        <p className={styles.heroText}>
          Deposit documents and notes, ask questions, and inspect the exact evidence behind every
          answer. Revisions are tracked; conflicts are surfaced; nothing is invented.
        </p>
      </Reveal>

      {authStatus === "signed_in" && <Onboarding />}

      <div className={styles.grid}>
        <Reveal delay={0.05}>
          <Link to="/app/workspace" className={styles.card}>
            <span className={styles.cardIcon}>
              <BookOpen size={20} />
            </span>
            <h2 className={styles.cardTitle}>Knowledge</h2>
            <p className={styles.cardText}>
              {data.kind === "ready"
                ? `${data.data.sources.length} source${data.data.sources.length === 1 ? "" : "s"} in your first workspace`
                : "Documents, notes and versions"}
            </p>
          </Link>
        </Reveal>
        <Reveal delay={0.1}>
          <Link to="/app/conversations" className={styles.card}>
            <span className={styles.cardIcon}>
              <MessagesSquare size={20} />
            </span>
            <h2 className={styles.cardTitle}>Conversations</h2>
            <p className={styles.cardText}>
              {data.kind === "ready"
                ? `${data.data.conversations.length} conversation${data.data.conversations.length === 1 ? "" : "s"}`
                : "Orchestrated and direct specialist modes"}
            </p>
          </Link>
        </Reveal>
        <Reveal delay={0.15}>
          <Link to="/app/agents" className={styles.card}>
            <span className={styles.cardIcon}>
              <Archive size={20} />
            </span>
            <h2 className={styles.cardTitle}>Agents</h2>
            <p className={styles.cardText}>One orchestrator, three specialists</p>
          </Link>
        </Reveal>
        <Reveal delay={0.2}>
          <Link to="/app/sources" className={styles.card}>
            <span className={styles.cardIcon}>
              <GitBranch size={20} />
            </span>
            <h2 className={styles.cardTitle}>Conflicts</h2>
            <p className={styles.cardText}>
              {data.kind === "ready"
                ? `${unresolvedConflicts} unresolved`
                : "Reported, never auto-resolved"}
            </p>
          </Link>
        </Reveal>
      </div>

      {authStatus === "signed_in" && (
        <section className={styles.section} aria-labelledby="recent-heading">
          <h2 id="recent-heading" className={styles.sectionTitle}>
            Recent sources
          </h2>
          {data.kind === "loading" && <Spinner label="Loading your workspace…" />}
          {data.kind === "error" && (
            <ErrorState message={data.message} code={data.code} onRetry={loadDashboard} />
          )}
          {data.kind === "ready" && data.data.sources.length === 0 && (
            <EmptyState
              title="No sources yet"
              description="Upload a document or create a note in the Knowledge Workspace. Each source is versioned and indexed with full provenance."
              action={
                <Link to="/app/workspace" style={{ textDecoration: "none" }}>
                  <Button>Add knowledge</Button>
                </Link>
              }
            />
          )}
          {data.kind === "ready" && data.data.sources.length > 0 && (
            <ul className={styles.list}>
              {data.data.sources.slice(0, 5).map((source) => (
                <li key={source.id} className={styles.listItem}>
                  <span>
                    <span className={styles.listItemTitle}>{source.title}</span>
                    <span className={styles.listItemMeta}>
                      {" "}
                      · {source.source_type} · {new Date(source.submitted_at).toLocaleDateString()}
                    </span>
                  </span>
                  <Badge
                    tone={
                      source.processing_status === "ready"
                        ? "success"
                        : source.processing_status === "failed"
                          ? "danger"
                          : "warning"
                    }
                  >
                    {source.processing_status}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {authStatus !== "signed_in" && (
        <section className={styles.section}>
          <Spotlight className={styles.card} style={{ cursor: "default" }}>
            <span className={styles.cardIcon}>
              <ShieldCheck size={20} />
            </span>
            <h2 className={styles.cardTitle}>Sign in to begin</h2>
            <p className={styles.cardText}>
              Your knowledge is private to your account and protected by row-level security. Connect
              Supabase (docs/SUPABASE.md) and sign in to create workspaces.
            </p>
            <Link to="/signin" style={{ textDecoration: "none", alignSelf: "flex-start" }}>
              <Button>Sign in</Button>
            </Link>
          </Spotlight>
        </section>
      )}

      <section className={styles.statusSection} aria-labelledby="status-heading">
        <h2 id="status-heading" className={styles.sectionTitle}>
          System status
        </h2>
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

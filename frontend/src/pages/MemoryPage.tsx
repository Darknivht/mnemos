/**
 * Memory workspace (Stage 4, gap G9): current vs historical passages with
 * revision status, supersession links, explicit corrections and actual
 * model usage. Superseded information is visually distinguished and never
 * presented as unquestionably current.
 */
import { useCallback, useEffect, useState } from "react";

import { useAuth } from "../app/auth";
import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { useToast } from "../components/ui/toastContext";
import { config } from "../config";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import { ChatApi } from "../lib/chatApi";
import type { Workspace } from "../lib/contracts";
import { InsightsApi, type MemoryList, type UsageSummary } from "../lib/insightsApi";
import { WorkspaceApi } from "../lib/workspaceApi";
import styles from "./MemoryPage.module.css";

const client = new ApiClient(config.apiBasePath);

type StatusFilter = "all" | "current" | "superseded" | "disputed";

export default function MemoryPage() {
  const { status, session } = useAuth();
  const { notify } = useToast();
  const token = session?.access_token ?? null;

  const [workspaces, setWorkspaces] = useState<AsyncState<Workspace[]>>(loading);
  const [workspaceId, setWorkspaceId] = useState("");
  const [memory, setMemory] = useState<AsyncState<MemoryList>>(loading);
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [filter, setFilter] = useState<StatusFilter>("all");
  const [correcting, setCorrecting] = useState<string | null>(null);
  const [correctionText, setCorrectionText] = useState("");
  const [busy, setBusy] = useState(false);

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

  const loadMemory = useCallback(() => {
    if (!token || !workspaceId) return;
    const api = new InsightsApi(client, token);
    api
      .memory(workspaceId)
      .then((data) => setMemory({ kind: "ready", data }))
      .catch((err: unknown) => setMemory(toErrorState(err)));
    api
      .usage(workspaceId)
      .then(setUsage)
      .catch(() => setUsage(null));
  }, [token, workspaceId]);

  useEffect(() => {
    if (status === "signed_in") loadWorkspaces();
  }, [status, loadWorkspaces]);

  useEffect(() => {
    if (status === "signed_in" && workspaceId) loadMemory();
  }, [status, workspaceId, loadMemory]);

  if (status !== "signed_in" || !token) {
    return (
      <>
        <PageHeader
          title="Memory"
          description="What MNEMOS currently knows, where it came from, what changed and what remains disputed."
        />
        <EmptyState
          title="Sign in to view memory"
          description="Memory is private to your workspace."
        />
      </>
    );
  }

  const submitCorrection = async (chunkId: string) => {
    if (!correctionText.trim()) return;
    setBusy(true);
    try {
      await new ChatApi(client, token).correctChunk(
        chunkId,
        correctionText.trim(),
        "User correction from memory workspace",
      );
      notify("success", "Correction recorded. The previous version is preserved and linked.");
      setCorrecting(null);
      setCorrectionText("");
      setMemory(loading);
      loadMemory();
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Correction failed.");
    } finally {
      setBusy(false);
    }
  };

  const visibleChunks =
    memory.kind === "ready"
      ? memory.data.chunks.filter((c) => filter === "all" || c.revision_status === filter)
      : [];

  return (
    <>
      <PageHeader
        title="Memory"
        description="Current knowledge, historical versions and explicit revisions. Superseded passages are kept for traceability — never silently erased."
      />
      <div className={styles.layout}>
        <div className={styles.toolbar}>
          {workspaces.kind === "ready" && workspaces.data.length > 0 && (
            <select
              className={styles.select}
              aria-label="Workspace"
              value={workspaceId}
              onChange={(event) => setWorkspaceId(event.target.value)}
            >
              {workspaces.data.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          )}
          {(["all", "current", "superseded", "disputed"] as StatusFilter[]).map((f) => (
            <button
              key={f}
              type="button"
              className={`${styles.filter} ${filter === f ? styles.filterActive : ""}`}
              aria-pressed={filter === f}
              onClick={() => setFilter(f)}
            >
              {f}
            </button>
          ))}
        </div>

        {usage && (
          <section aria-label="Model usage">
            <h2 style={{ fontSize: "var(--text-base)" }}>Recorded model usage</h2>
            <div className={styles.usageGrid}>
              <div className={styles.usageCard}>
                <div className={styles.usageValue}>{usage.requests}</div>
                <div className={styles.usageLabel}>requests traced</div>
              </div>
              <div className={styles.usageCard}>
                <div className={styles.usageValue}>{usage.model_calls}</div>
                <div className={styles.usageLabel}>model calls</div>
              </div>
              <div className={styles.usageCard}>
                <div className={styles.usageValue}>
                  {usage.prompt_tokens + usage.completion_tokens}
                </div>
                <div className={styles.usageLabel}>total tokens (measured)</div>
              </div>
            </div>
            <p className={styles.meta}>
              Token counts are actual recorded usage. Cost is not estimated here because provider
              pricing is not stored.
            </p>
          </section>
        )}

        <section aria-label="Knowledge passages">
          <h2 style={{ fontSize: "var(--text-base)" }}>Passages</h2>
          {memory.kind === "loading" && <Spinner label="Loading memory…" />}
          {memory.kind === "error" && (
            <ErrorState message={memory.message} code={memory.code} onRetry={loadMemory} />
          )}
          {memory.kind === "ready" && visibleChunks.length === 0 && (
            <EmptyState
              title="No passages match"
              description="Add knowledge in the workspace, or change the status filter."
            />
          )}
          {memory.kind === "ready" && visibleChunks.length > 0 && (
            <ul className={styles.list}>
              {visibleChunks.map((chunk) => (
                <li
                  key={chunk.id}
                  className={`${styles.item} ${chunk.revision_status === "superseded" ? styles.itemSuperseded : ""}`}
                >
                  <div className={styles.itemHeader}>
                    <Badge
                      tone={
                        chunk.revision_status === "current"
                          ? "success"
                          : chunk.revision_status === "disputed"
                            ? "warning"
                            : "neutral"
                      }
                    >
                      {chunk.revision_status}
                    </Badge>
                    <span className={styles.meta}>
                      {chunk.page_label ?? `chars ${chunk.start_offset}–${chunk.end_offset}`} ·{" "}
                      {new Date(chunk.capture_ts).toLocaleString()}
                    </span>
                  </div>
                  <p className={styles.content}>{chunk.content}</p>
                  {chunk.superseded_by_chunk && (
                    <span className={styles.meta}>
                      Superseded by a newer passage (link recorded; history preserved).
                    </span>
                  )}
                  {chunk.revision_status === "current" && (
                    <div>
                      <Button
                        variant="ghost"
                        onClick={() => setCorrecting(correcting === chunk.id ? null : chunk.id)}
                      >
                        {correcting === chunk.id ? "Cancel" : "Correct this passage"}
                      </Button>
                      {correcting === chunk.id && (
                        <div
                          style={{
                            display: "flex",
                            flexDirection: "column",
                            gap: "var(--space-2)",
                            marginTop: "var(--space-2)",
                          }}
                        >
                          <label className="sr-only" htmlFor={`mem-correct-${chunk.id}`}>
                            Corrected text
                          </label>
                          <textarea
                            id={`mem-correct-${chunk.id}`}
                            className={styles.select}
                            style={{ minHeight: 80, resize: "vertical" }}
                            placeholder="Write the corrected statement. The original is preserved."
                            value={correctionText}
                            onChange={(e) => setCorrectionText(e.target.value)}
                          />
                          <Button
                            disabled={busy || !correctionText.trim()}
                            onClick={() => void submitCorrection(chunk.id)}
                          >
                            {busy ? "Applying…" : "Apply correction"}
                          </Button>
                        </div>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}

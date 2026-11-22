/**
 * Knowledge panel (Phase 2B): real upload, note creation, source listing,
 * processing states and source details. No fake documents or percentages.
 */
import { useCallback, useEffect, useRef, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";

import { useAuth } from "../../app/auth";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { Spinner } from "../../components/ui/Spinner";
import { config } from "../../config";
import { ApiClient } from "../../lib/api";
import { loading, toErrorState, type AsyncState } from "../../lib/asyncState";
import type { Workspace } from "../../lib/contracts";
import { KnowledgeApi } from "../../lib/knowledgeApi";
import type { ProcessingStatus, SourceDetail, SourceRecord } from "../../lib/knowledgeContracts";
import { WorkspaceApi } from "../../lib/workspaceApi";
import styles from "./KnowledgePanel.module.css";

const client = new ApiClient(config.apiBasePath);

const STATUS_TONE: Record<ProcessingStatus, "neutral" | "success" | "warning" | "danger"> = {
  pending: "neutral",
  extracting: "warning",
  extracted: "warning",
  chunking: "warning",
  indexing: "warning",
  ready: "success",
  failed: "danger",
};

export function KnowledgePanel({ refreshKey = 0 }: { refreshKey?: number }) {
  const { status, session } = useAuth();
  const token = session?.access_token ?? null;

  const [workspaces, setWorkspaces] = useState<AsyncState<Workspace[]>>(loading);
  const [workspaceId, setWorkspaceId] = useState<string>("");
  const [sources, setSources] = useState<AsyncState<SourceRecord[]>>(loading);
  const [detail, setDetail] = useState<SourceDetail | null>(null);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [showNoteForm, setShowNoteForm] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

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

  const loadSources = useCallback(() => {
    if (!token || !workspaceId) return;
    new KnowledgeApi(client, token)
      .list(workspaceId)
      .then((result) => setSources({ kind: "ready", data: result.sources }))
      .catch((err: unknown) => setSources(toErrorState(err)));
  }, [token, workspaceId]);

  useEffect(() => {
    if (status === "signed_in") loadWorkspaces();
  }, [status, loadWorkspaces, refreshKey]);

  useEffect(() => {
    if (status === "signed_in" && workspaceId) {
      loadSources();
    }
  }, [status, workspaceId, loadSources]);

  if (status !== "signed_in" || !token) {
    return (
      <EmptyState
        title="Sign in to manage knowledge"
        description="Sources are private to your account and protected by row-level security."
      />
    );
  }

  const api = new KnowledgeApi(client, token);

  const handleUpload = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file || !workspaceId) return;
    setBusy(true);
    setActionError(null);
    try {
      await api.upload(workspaceId, file);
      loadSources();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleNote = async (event: FormEvent) => {
    event.preventDefault();
    if (!workspaceId || !noteTitle.trim() || !noteContent.trim()) return;
    setBusy(true);
    setActionError(null);
    try {
      await api.createNote(workspaceId, noteTitle.trim(), noteContent);
      setNoteTitle("");
      setNoteContent("");
      setShowNoteForm(false);
      loadSources();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Note creation failed.");
    } finally {
      setBusy(false);
    }
  };

  const openDetail = async (sourceId: string) => {
    setActionError(null);
    try {
      setDetail(await api.detail(sourceId));
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Could not load source details.");
    }
  };

  const handleDelete = async (sourceId: string) => {
    setBusy(true);
    setActionError(null);
    try {
      await api.remove(sourceId);
      setDetail(null);
      loadSources();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Delete failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={styles.section}>
      <div className={styles.toolbar}>
        <label className="sr-only" htmlFor="workspace-select">
          Workspace
        </label>
        {workspaces.kind === "ready" && workspaces.data.length > 0 ? (
          <select
            id="workspace-select"
            className={styles.workspaceSelect}
            value={workspaceId}
            onChange={(event) => {
              setSources(loading);
              setWorkspaceId(event.target.value);
              setDetail(null);
            }}
          >
            {workspaces.data.map((workspace) => (
              <option key={workspace.id} value={workspace.id}>
                {workspace.name}
              </option>
            ))}
          </select>
        ) : (
          <span className={styles.uploadHint}>Create a workspace above first.</span>
        )}
        <Button
          variant="secondary"
          disabled={!workspaceId || busy}
          onClick={() => fileInputRef.current?.click()}
        >
          {busy ? "Working…" : "Upload document"}
        </Button>
        <Button
          variant="secondary"
          disabled={!workspaceId || busy}
          onClick={() => setShowNoteForm((value) => !value)}
        >
          {showNoteForm ? "Cancel note" : "New note"}
        </Button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".txt,.md,.markdown,.pdf,.docx,text/plain,text/markdown,application/pdf"
          className="sr-only"
          aria-label="Choose document to upload"
          onChange={handleUpload}
        />
      </div>

      {actionError && <ErrorState message={actionError} />}

      {showNoteForm && (
        <form className={styles.noteForm} onSubmit={handleNote}>
          <label className="sr-only" htmlFor="note-title">
            Note title
          </label>
          <input
            id="note-title"
            className={styles.noteInput}
            placeholder="Note title"
            value={noteTitle}
            maxLength={300}
            onChange={(event) => setNoteTitle(event.target.value)}
          />
          <label className="sr-only" htmlFor="note-content">
            Note content
          </label>
          <textarea
            id="note-content"
            className={styles.noteTextarea}
            placeholder="Write your note… it becomes a traceable source."
            value={noteContent}
            onChange={(event) => setNoteContent(event.target.value)}
          />
          <Button type="submit" disabled={busy || !noteTitle.trim() || !noteContent.trim()}>
            Save note
          </Button>
        </form>
      )}

      <div className={styles.uploadZone}>
        <strong>Supported inputs</strong>
        <p className={styles.uploadHint}>
          Plain text (.txt), Markdown (.md), text-based PDF (.pdf), Word (.docx), and notes. Max 20
          MiB. Scanned PDFs without extractable text are rejected — OCR is not implemented.
          Duplicate content is detected and not re-ingested.
        </p>
      </div>

      {sources.kind === "loading" && <Spinner label="Loading sources…" />}
      {sources.kind === "error" && (
        <ErrorState message={sources.message} code={sources.code} onRetry={loadSources} />
      )}
      {sources.kind === "ready" && sources.data.length === 0 && (
        <EmptyState
          title="No sources yet"
          description="Upload a document or create a note. Each source is versioned, chunked and indexed with full provenance."
        />
      )}
      {sources.kind === "ready" && sources.data.length > 0 && (
        <ul className={styles.list}>
          {sources.data.map((source) => (
            <li key={source.id} className={styles.item}>
              <div className={styles.itemMain}>
                <h3 className={styles.itemTitle}>{source.title}</h3>
                <span className={styles.itemMeta}>
                  {source.source_type} · {new Date(source.submitted_at).toLocaleString()}
                  {source.byte_size !== null && ` · ${(source.byte_size / 1024).toFixed(1)} KiB`}
                </span>
                {source.processing_status === "failed" && source.processing_error && (
                  <span className={styles.itemMeta}>{source.processing_error}</span>
                )}
              </div>
              <div className={styles.itemActions}>
                <Badge tone={STATUS_TONE[source.processing_status]}>
                  {source.processing_status}
                </Badge>
                <Button variant="ghost" onClick={() => void openDetail(source.id)}>
                  Details
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {detail && (
        <section className={styles.detail} aria-label="Source details">
          <h3>{detail.source.title}</h3>
          <div className={styles.detailGrid}>
            <div>
              <span className={styles.detailLabel}>Type</span>
              {detail.source.source_type}
            </div>
            <div>
              <span className={styles.detailLabel}>Media type</span>
              {detail.source.media_type ?? "—"}
            </div>
            <div>
              <span className={styles.detailLabel}>Versions</span>
              {detail.versions.length}
            </div>
            <div>
              <span className={styles.detailLabel}>Indexed chunks</span>
              {detail.chunk_count}
            </div>
            <div>
              <span className={styles.detailLabel}>Content hash (sha256)</span>
              <code>{detail.source.content_hash?.slice(0, 16)}…</code>
            </div>
            <div>
              <span className={styles.detailLabel}>Status</span>
              {detail.source.processing_status}
            </div>
          </div>
          <div className={styles.itemActions}>
            <Button variant="ghost" onClick={() => setDetail(null)}>
              Close
            </Button>
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => void handleDelete(detail.source.id)}
            >
              Delete source
            </Button>
          </div>
        </section>
      )}
    </div>
  );
}

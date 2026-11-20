/**
 * Conversations (Phase 3B/4B): real orchestrated and direct-specialist
 * conversations against the backend. History, evidence inspection and
 * corrections are wired to actual APIs. When Supabase or the model is not
 * configured, the page states that honestly — no fake answers.
 */
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";

import { useAuth } from "../app/auth";
import { AnswerPanel } from "../components/conversation/AnswerPanel";
import { ExecutionTrace } from "../components/conversation/ExecutionTrace";
import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorState } from "../components/ui/ErrorState";
import { Spinner } from "../components/ui/Spinner";
import { config } from "../config";
import { AGENTS } from "../features/agents/agentDirectory";
import { ApiClient } from "../lib/api";
import { loading, toErrorState, type AsyncState } from "../lib/asyncState";
import { ChatApi } from "../lib/chatApi";
import type { ConversationDetail, ConversationRecord, GroundedAnswer } from "../lib/chatContracts";
import type { Workspace } from "../lib/contracts";
import { WorkspaceApi } from "../lib/workspaceApi";
import styles from "./ConversationsPage.module.css";

const client = new ApiClient(config.apiBasePath);
const SPECIALISTS = AGENTS.filter((agent) => agent.id !== "orchestrator");

type Mode =
  { kind: "orchestrated" } | { kind: "direct"; agentId: "retrieval" | "memory" | "verification" };

export default function ConversationsPage() {
  const { status, session } = useAuth();
  const token = session?.access_token ?? null;

  const [workspaces, setWorkspaces] = useState<AsyncState<Workspace[]>>(loading);
  const [workspaceId, setWorkspaceId] = useState("");
  const [mode, setMode] = useState<Mode>({ kind: "orchestrated" });
  const [conversations, setConversations] = useState<ConversationRecord[]>([]);
  const [active, setActive] = useState<ConversationDetail | null>(null);
  const [latestAnswer, setLatestAnswer] = useState<GroundedAnswer | null>(null);
  const [lastInteractionId, setLastInteractionId] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [baseline, setBaseline] = useState(false);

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

  const loadConversations = useCallback(() => {
    if (!token || !workspaceId) return;
    new ChatApi(client, token)
      .listConversations(workspaceId)
      .then((result) => setConversations(result.conversations))
      .catch(() => setConversations([]));
  }, [token, workspaceId]);

  useEffect(() => {
    if (status === "signed_in") loadWorkspaces();
  }, [status, loadWorkspaces]);

  useEffect(() => {
    if (status === "signed_in" && workspaceId) loadConversations();
  }, [status, workspaceId, loadConversations]);

  if (status !== "signed_in" || !token) {
    return (
      <>
        <PageHeader
          title="Conversations"
          description="Talk to the MNEMOS orchestrator or directly to a specialist. Answers are grounded in your stored knowledge with claim-level verification."
        />
        <EmptyState
          title="Sign in to start a conversation"
          description="Conversations are private to your account. Supabase must also be configured (docs/SUPABASE.md)."
        />
      </>
    );
  }

  const api = new ChatApi(client, token);

  const openConversation = async (conversationId: string) => {
    setError(null);
    try {
      const detail = await api.getConversation(workspaceId, conversationId);
      setActive(detail);
      const lastAssistant = [...detail.messages].reverse().find((m) => m.role === "assistant");
      if (lastAssistant) {
        setLatestAnswer({
          answer_text: lastAssistant.content,
          claims: lastAssistant.claims ?? [],
          answer_status: lastAssistant.answer_status ?? "unverified",
          evidence_refs: lastAssistant.evidence_refs ?? [],
          model_id: lastAssistant.model_id,
          generation_meta: lastAssistant.generation_meta ?? {},
          decline_reason: null,
        });
      } else {
        setLatestAnswer(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load conversation.");
    }
  };

  const handleAsk = async (event: FormEvent) => {
    event.preventDefault();
    if (!question.trim() || !workspaceId || asking) return;
    setAsking(true);
    setError(null);
    try {
      const result = await api.ask(workspaceId, question.trim(), {
        conversationId: active?.conversation.id,
        mode: mode.kind,
        agentId: mode.kind === "direct" ? mode.agentId : undefined,
        baseline,
      });
      setLatestAnswer(result.answer);
      setLastInteractionId(result.interaction_id);
      setQuestion("");
      loadConversations();
      // Reload the active conversation to show the persisted exchange.
      const listed = await api.listConversations(workspaceId);
      const newest = listed.conversations[0];
      if (newest) {
        setActive(await api.getConversation(workspaceId, newest.id));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "The question could not be answered.");
    } finally {
      setAsking(false);
    }
  };

  const handleCorrect = async (chunkId: string, text: string, reason: string) => {
    await api.correctChunk(chunkId, text, reason);
  };

  const agentLabel =
    mode.kind === "orchestrated"
      ? "MNEMOS Orchestrator"
      : (AGENTS.find((a) => a.id === mode.agentId)?.name ?? "Specialist");

  return (
    <>
      <PageHeader
        title="Conversations"
        description="Orchestrated mode coordinates retrieval, generation and verification. Direct mode talks to one specialist through the same security and provenance boundaries."
      />
      <div className={styles.layout}>
        <div className={styles.controls}>
          {workspaces.kind === "ready" && workspaces.data.length > 0 && (
            <select
              className={styles.select}
              aria-label="Workspace"
              value={workspaceId}
              onChange={(event) => {
                setWorkspaceId(event.target.value);
                setActive(null);
                setLatestAnswer(null);
              }}
            >
              {workspaces.data.map((workspace) => (
                <option key={workspace.id} value={workspace.id}>
                  {workspace.name}
                </option>
              ))}
            </select>
          )}
          <button
            type="button"
            className={`${styles.modeOption} ${mode.kind === "orchestrated" ? styles.modeOptionActive : ""}`}
            aria-pressed={mode.kind === "orchestrated"}
            onClick={() => setMode({ kind: "orchestrated" })}
          >
            Orchestrated
          </button>
          {SPECIALISTS.map((agent) => {
            const activeMode = mode.kind === "direct" && mode.agentId === agent.id;
            return (
              <button
                key={agent.id}
                type="button"
                className={`${styles.modeOption} ${activeMode ? styles.modeOptionActive : ""}`}
                aria-pressed={activeMode}
                onClick={() =>
                  setMode({
                    kind: "direct",
                    agentId: agent.id as "retrieval" | "memory" | "verification",
                  })
                }
              >
                {agent.name.replace(" Specialist", "")}
              </button>
            );
          })}
          <label
            className={styles.historyMeta}
            style={{ display: "inline-flex", gap: 6, alignItems: "center" }}
          >
            <input
              type="checkbox"
              checked={baseline}
              onChange={(e) => setBaseline(e.target.checked)}
            />
            Baseline RAG (evaluation)
          </label>
        </div>

        <p className={styles.historyMeta}>
          Current agent: <strong>{agentLabel}</strong>{" "}
          <Badge tone={mode.kind === "orchestrated" ? "accent" : "neutral"}>
            {mode.kind === "orchestrated" ? "Orchestrated" : "Direct specialist"}
          </Badge>
        </p>

        {error && <ErrorState message={error} />}

        <div className={styles.twoCol}>
          <aside className={styles.history} aria-label="Conversation history">
            <h2 style={{ fontSize: "var(--text-base)" }}>History</h2>
            {conversations.length === 0 && (
              <p className={styles.historyMeta}>No conversations yet.</p>
            )}
            {conversations.map((conversation) => (
              <button
                key={conversation.id}
                type="button"
                className={`${styles.historyItem} ${active?.conversation.id === conversation.id ? styles.historyItemActive : ""}`}
                onClick={() => void openConversation(conversation.id)}
              >
                {conversation.title}
                <span className={styles.historyMeta}>
                  {conversation.mode}
                  {conversation.agent_id ? ` · ${conversation.agent_id}` : ""} ·{" "}
                  {new Date(conversation.updated_at).toLocaleString()}
                </span>
              </button>
            ))}
          </aside>

          <div className={styles.messages}>
            {active?.messages
              .filter((message) => message.role === "user")
              .map((message) => (
                <div key={message.id} className={styles.userMessage}>
                  {message.content}
                </div>
              ))}
            {asking && <Spinner label="Retrieving, generating and verifying…" />}
            {latestAnswer && !asking && (
              <AnswerPanel answer={latestAnswer} onCorrect={handleCorrect} />
            )}
            {lastInteractionId && token && !asking && (
              <ExecutionTrace interactionId={lastInteractionId} token={token} />
            )}
            {!latestAnswer && !asking && (
              <EmptyState
                title="Ask about your stored knowledge"
                description="Answers cite exact passages and versions. If the corpus cannot answer, you get an explicit insufficient-evidence response — never an invented answer. Requires OPENROUTER_API_KEY and a configured model."
              />
            )}
            <form className={styles.composer} onSubmit={handleAsk}>
              <label className="sr-only" htmlFor="question-input">
                Question
              </label>
              <textarea
                id="question-input"
                className={styles.composerInput}
                rows={2}
                placeholder="Ask a question about your documents and notes…"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                disabled={asking}
              />
              <Button type="submit" disabled={asking || !question.trim() || !workspaceId}>
                {asking ? "Working…" : "Ask"}
              </Button>
            </form>
          </div>
        </div>
      </div>
    </>
  );
}

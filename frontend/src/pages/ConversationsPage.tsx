/**
 * Conversations (Phase 1C): structural foundation for both conversation
 * modes. No conversations are persisted and no AI execution exists yet —
 * the page states this honestly. Mode selection demonstrates the intended
 * distinction between orchestrated and direct specialist conversations.
 */
import { useState } from "react";

import { ConversationSurface } from "../components/conversation/ConversationSurface";
import type { ConversationMode } from "../components/conversation/types";
import { PageHeader } from "../components/layout/PageHeader";
import { AGENTS } from "../features/agents/agentDirectory";
import styles from "./ConversationsPage.module.css";

const DIRECT_OPTIONS = AGENTS.filter((agent) => agent.id !== "orchestrator");

export default function ConversationsPage() {
  const [mode, setMode] = useState<ConversationMode>({ kind: "orchestrated" });

  const conversation = {
    id: "preview",
    mode,
    title: mode.kind === "orchestrated" ? "Orchestrated conversation" : "Direct conversation",
    createdAt: new Date().toISOString(),
  };

  return (
    <>
      <PageHeader
        title="Conversations"
        description="Two modes are planned: talk to the MNEMOS orchestrator, or select a specialist and talk to it directly. Conversation execution arrives in Phase 3 — nothing is generated yet."
      />
      <div className={styles.layout}>
        <div className={styles.modePicker} role="radiogroup" aria-label="Conversation mode">
          <button
            type="button"
            role="radio"
            aria-checked={mode.kind === "orchestrated"}
            className={`${styles.modeOption} ${mode.kind === "orchestrated" ? styles.modeOptionActive : ""}`}
            onClick={() => setMode({ kind: "orchestrated" })}
          >
            Orchestrated
          </button>
          {DIRECT_OPTIONS.map((agent) => {
            const active = mode.kind === "direct" && mode.agentId === agent.id;
            return (
              <button
                key={agent.id}
                type="button"
                role="radio"
                aria-checked={active}
                className={`${styles.modeOption} ${active ? styles.modeOptionActive : ""}`}
                onClick={() => setMode({ kind: "direct", agentId: agent.id })}
              >
                {agent.name.replace(" Specialist", "")}
              </button>
            );
          })}
        </div>
        <p className={styles.modeDescription}>
          {mode.kind === "orchestrated"
            ? "The orchestrator will coordinate retrieval, memory and verification on your behalf."
            : "Direct specialist conversations will use the same authorization, provenance and verification boundaries as orchestrated ones."}
        </p>
        <ConversationSurface
          conversation={conversation}
          messages={[]}
          onSend={() => {
            /* execution arrives in Phase 3 */
          }}
          executionAvailable={false}
        />
      </div>
    </>
  );
}

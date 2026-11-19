/**
 * Conversation header (Phase 1C): agent identity + mode indicator.
 * Direct specialist conversations are visually distinguished from
 * orchestrated ones at all times (directive 1C.4).
 */
import { getAgent } from "../../features/agents/agentDirectory";
import { Badge } from "../ui/Badge";
import styles from "./ConversationHeader.module.css";
import { modeLabel, type ConversationMeta } from "./types";

export function ConversationHeader({ conversation }: { conversation: ConversationMeta }) {
  const { mode } = conversation;
  const agent = mode.kind === "direct" ? getAgent(mode.agentId) : undefined;
  const name = mode.kind === "orchestrated" ? "MNEMOS Orchestrator" : (agent?.name ?? "Specialist");
  const mark = mode.kind === "orchestrated" ? "M" : (agent?.name.charAt(0) ?? "S");

  return (
    <header className={styles.header}>
      <div className={styles.identity}>
        <span className={styles.agentMark} aria-hidden="true">
          {mark}
        </span>
        <div className={styles.titles}>
          <h2 className={styles.title}>{name}</h2>
          <p className={styles.subtitle}>
            {mode.kind === "orchestrated"
              ? "Coordinates retrieval, memory and verification"
              : (agent?.role ?? "Specialist")}
          </p>
        </div>
      </div>
      <div className={styles.modeBadges}>
        <Badge tone={mode.kind === "orchestrated" ? "accent" : "neutral"}>{modeLabel(mode)}</Badge>
        <Badge tone="warning">not operational yet</Badge>
      </div>
    </header>
  );
}

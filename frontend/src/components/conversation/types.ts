/**
 * Shared conversation types (Phase 1C).
 *
 * Two modes are structurally supported (directive 1C.4):
 *  A — orchestrated: the user talks to the MNEMOS orchestrator.
 *  B — direct: the user talks to one specialist.
 * Direct mode never bypasses authorization/provenance/verification once
 * implemented; the mode is part of every conversation's identity.
 *
 * No AI execution exists yet: these types describe the future contract so
 * components can be built and tested without fake assistant behaviour.
 */
import type { AgentId } from "../../features/agents/agentDirectory";

export type ConversationMode = { kind: "orchestrated" } | { kind: "direct"; agentId: AgentId };

export type MessageRole = "user" | "assistant";

/** Evidence reference placeholder — resolves to chunk/version/offsets later. */
export interface EvidenceRefPlaceholder {
  refId: string;
  sourceFilename?: string;
  pageLabel?: string;
}

export interface ConversationMessage {
  id: string;
  role: MessageRole;
  content: string;
  createdAt: string;
  /** Assistant messages only; empty until evidence handling is implemented. */
  evidence?: EvidenceRefPlaceholder[];
  /** Assistant messages only; verification status arrives in Phase 3. */
  verification?: "supported" | "partly_supported" | "unsupported" | "unverified";
}

export interface ConversationMeta {
  id: string;
  mode: ConversationMode;
  title: string;
  createdAt: string;
}

export function modeLabel(mode: ConversationMode): string {
  return mode.kind === "orchestrated" ? "Orchestrated" : "Direct specialist";
}

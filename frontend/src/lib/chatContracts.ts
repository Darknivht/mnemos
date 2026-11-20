/** Chat + memory API types — mirror of backend contracts (Phase 3/4). */
import type { EvidenceReference } from "./knowledgeContracts";

export type ClaimVerdict =
  | "supported"
  | "partially_supported"
  | "unsupported"
  | "contradicted"
  | "insufficient_evidence"
  | "verification_failed";

export type AnswerStatus =
  | "supported"
  | "partly_supported"
  | "unsupported"
  | "unverified"
  | "insufficient_evidence"
  | "conflict"
  | "error";

export interface VerifiedClaim {
  claim_id: string;
  claim_text: string;
  evidence_ids: string[];
  verdict: ClaimVerdict;
  verification_reason: string;
}

export interface GroundedAnswer {
  answer_text: string;
  claims: VerifiedClaim[];
  answer_status: AnswerStatus;
  evidence_refs: EvidenceReference[];
  model_id: string | null;
  generation_meta: Record<string, unknown>;
  decline_reason: string | null;
}

export interface AskResponse {
  answer: GroundedAnswer;
  interaction_id: string;
  evidence_count: number;
}

export interface ConversationRecord {
  id: string;
  workspace_id: string;
  owner_id: string;
  mode: "orchestrated" | "direct";
  agent_id: string | null;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface MessageRecord {
  id: string;
  conversation_id: string;
  ordinal: number;
  role: "user" | "assistant" | "system";
  content: string;
  answer_status: AnswerStatus | null;
  claims: VerifiedClaim[] | null;
  evidence_refs: EvidenceReference[] | null;
  model_id: string | null;
  generation_meta: Record<string, unknown> | null;
  created_at: string;
}

export interface ConversationDetail {
  conversation: ConversationRecord;
  messages: MessageRecord[];
}

export interface ConversationList {
  conversations: ConversationRecord[];
}

export interface CorrectionResult {
  old_chunk_id: string;
  new_chunk_id: string;
  new_version_id: string;
  relation: string;
  status: string;
}

export interface ConflictRecord {
  id: string;
  workspace_id: string;
  chunk_ids: string[];
  description: string;
  detection_method: string;
  status: "unresolved" | "user_review_required" | "resolved" | "dismissed";
  resolution_note: string | null;
  created_at: string;
}

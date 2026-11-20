/**
 * Answer panel (Phase 3C/4A): claim-level verification display, evidence
 * inspection and the correction workflow. Only verification-established
 * relationships are shown as support; no fake citations.
 */
import { useState } from "react";

import type { AnswerStatus, ClaimVerdict, GroundedAnswer } from "../../lib/chatContracts";
import type { EvidenceReference } from "../../lib/knowledgeContracts";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import styles from "./AnswerPanel.module.css";

const STATUS_TONE: Record<AnswerStatus, "success" | "warning" | "danger" | "neutral" | "accent"> = {
  supported: "success",
  partly_supported: "warning",
  unsupported: "danger",
  unverified: "warning",
  insufficient_evidence: "neutral",
  conflict: "danger",
  error: "danger",
};

const VERDICT_TONE: Record<ClaimVerdict, "success" | "warning" | "danger" | "neutral"> = {
  supported: "success",
  partially_supported: "warning",
  unsupported: "danger",
  contradicted: "danger",
  insufficient_evidence: "neutral",
  verification_failed: "warning",
};

const STATUS_LABEL: Record<AnswerStatus, string> = {
  supported: "Supported",
  partly_supported: "Partly supported",
  unsupported: "Unsupported",
  unverified: "Unverified",
  insufficient_evidence: "Insufficient evidence",
  conflict: "Conflict reported",
  error: "Error",
};

interface AnswerPanelProps {
  answer: GroundedAnswer;
  onCorrect?: (chunkId: string, text: string, reason: string) => Promise<void>;
}

function evidenceFor(answer: GroundedAnswer, ids: string[]): EvidenceReference[] {
  return answer.evidence_refs.filter((ref) => ids.includes(ref.chunk_id));
}

export function AnswerPanel({ answer, onCorrect }: AnswerPanelProps) {
  const [correcting, setCorrecting] = useState<string | null>(null);
  const [correctionText, setCorrectionText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submitCorrection = async (chunkId: string) => {
    if (!onCorrect || !correctionText.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await onCorrect(chunkId, correctionText.trim(), "User correction from answer inspection");
      setCorrecting(null);
      setCorrectionText("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Correction failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className={styles.panel} aria-label="Answer and evidence">
      <div className={styles.statusRow}>
        <Badge tone={STATUS_TONE[answer.answer_status]}>{STATUS_LABEL[answer.answer_status]}</Badge>
        {answer.model_id && <Badge tone="neutral">model: {answer.model_id}</Badge>}
        {answer.generation_meta.baseline === true && <Badge tone="accent">baseline RAG</Badge>}
      </div>

      <p className={styles.answerText}>{answer.answer_text}</p>

      {answer.claims.length > 0 && (
        <ul className={styles.claims} aria-label="Claims">
          {answer.claims.map((claim) => {
            const refs = evidenceFor(answer, claim.evidence_ids);
            return (
              <li key={claim.claim_id} className={styles.claim}>
                <div className={styles.claimHeader}>
                  <p className={styles.claimText}>{claim.claim_text}</p>
                  <Badge tone={VERDICT_TONE[claim.verdict]}>
                    {claim.verdict.replace(/_/g, " ")}
                  </Badge>
                </div>
                {claim.verification_reason && (
                  <p className={styles.claimReason}>{claim.verification_reason}</p>
                )}
                {refs.length > 0 ? (
                  <div className={styles.evidenceList}>
                    {refs.map((ref) => (
                      <div key={ref.chunk_id} className={styles.evidenceItem}>
                        <span className={styles.evidenceTitle}>
                          {ref.source_title} · v{ref.version_number}
                        </span>
                        <span className={styles.evidenceMeta}>
                          {ref.location.page_label ??
                            `chars ${ref.location.start_offset}–${ref.location.end_offset}`}{" "}
                          · status at retrieval: {ref.revision_status_at_retrieval}
                        </span>
                        {onCorrect && (
                          <div>
                            <Button
                              variant="ghost"
                              onClick={() =>
                                setCorrecting(correcting === ref.chunk_id ? null : ref.chunk_id)
                              }
                            >
                              {correcting === ref.chunk_id
                                ? "Cancel correction"
                                : "Correct this passage"}
                            </Button>
                            {correcting === ref.chunk_id && (
                              <div className={styles.correctionForm}>
                                <label className="sr-only" htmlFor={`correct-${ref.chunk_id}`}>
                                  Corrected text
                                </label>
                                <textarea
                                  id={`correct-${ref.chunk_id}`}
                                  className={styles.correctionInput}
                                  placeholder="Write the corrected statement. The original is preserved and linked."
                                  value={correctionText}
                                  onChange={(event) => setCorrectionText(event.target.value)}
                                />
                                {error && <p className={styles.claimReason}>{error}</p>}
                                <Button
                                  disabled={busy || !correctionText.trim()}
                                  onClick={() => void submitCorrection(ref.chunk_id)}
                                >
                                  {busy ? "Applying…" : "Apply correction"}
                                </Button>
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className={styles.claimReason}>
                    No resolvable evidence is attached to this claim.
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {answer.answer_status === "insufficient_evidence" && (
        <p className={styles.claimReason}>
          {answer.decline_reason ??
            "The stored knowledge does not contain an answer to this question."}
        </p>
      )}
      {answer.answer_status === "conflict" && (
        <p className={styles.claimReason}>
          Sources disagree. Both sides are retained; review the conflict in the workspace conflicts
          list. The system does not choose a side automatically.
        </p>
      )}
    </section>
  );
}

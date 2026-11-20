/**
 * AnswerPanel tests (Phase 3C/4A): verification-established support only,
 * honest statuses, correction workflow wiring.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import type { GroundedAnswer } from "../../lib/chatContracts";
import { AnswerPanel } from "./AnswerPanel";

const answer: GroundedAnswer = {
  answer_text: "The deadline is Friday.",
  answer_status: "supported",
  model_id: "test/model",
  generation_meta: {},
  decline_reason: null,
  claims: [
    {
      claim_id: "c1",
      claim_text: "The deadline is Friday.",
      evidence_ids: ["ev1"],
      verdict: "supported",
      verification_reason: "Stated directly in the syllabus.",
    },
    {
      claim_id: "c2",
      claim_text: "The portal opens at noon.",
      evidence_ids: [],
      verdict: "insufficient_evidence",
      verification_reason: "No resolvable evidence.",
    },
  ],
  evidence_refs: [
    {
      chunk_id: "ev1",
      source_id: "s1",
      document_version_id: "v1",
      workspace_id: "ws1",
      version_number: 2,
      ordinal: 3,
      source_title: "Syllabus",
      location: { start_offset: 10, end_offset: 40, page_label: "p. 2", section_label: null },
      capture_ts: "2026-11-20T10:00:00Z",
      revision_status_at_retrieval: "current",
    },
  ],
};

describe("AnswerPanel", () => {
  it("shows answer status and per-claim verdicts", () => {
    render(<AnswerPanel answer={answer} />);
    expect(screen.getByText("Supported")).toBeInTheDocument();
    expect(screen.getByText("Stated directly in the syllabus.")).toBeInTheDocument();
    expect(screen.getByText("insufficient evidence")).toBeInTheDocument();
  });

  it("shows evidence with source, version and location", () => {
    render(<AnswerPanel answer={answer} />);
    expect(screen.getByText("Syllabus · v2")).toBeInTheDocument();
    expect(screen.getByText(/p\. 2 · status at retrieval: current/)).toBeInTheDocument();
  });

  it("does not show evidence for claims without resolvable refs", () => {
    render(<AnswerPanel answer={answer} />);
    expect(
      screen.getByText("No resolvable evidence is attached to this claim."),
    ).toBeInTheDocument();
  });

  it("offers correction only when a handler is provided and submits it", async () => {
    const user = userEvent.setup();
    const onCorrect = vi.fn().mockResolvedValue(undefined);
    render(<AnswerPanel answer={answer} onCorrect={onCorrect} />);
    await user.click(screen.getByRole("button", { name: "Correct this passage" }));
    await user.type(screen.getByLabelText("Corrected text"), "The deadline is Monday.");
    await user.click(screen.getByRole("button", { name: "Apply correction" }));
    expect(onCorrect).toHaveBeenCalledWith("ev1", "The deadline is Monday.", expect.any(String));
  });

  it("labels baseline answers distinctly", () => {
    render(
      <AnswerPanel
        answer={{ ...answer, generation_meta: { baseline: true }, answer_status: "unverified" }}
      />,
    );
    expect(screen.getByText("baseline RAG")).toBeInTheDocument();
    expect(screen.getByText("Unverified")).toBeInTheDocument();
  });

  it("explains insufficient-evidence and conflict outcomes", () => {
    const { rerender } = render(
      <AnswerPanel
        answer={{
          ...answer,
          answer_status: "insufficient_evidence",
          claims: [],
          evidence_refs: [],
          decline_reason: "Not covered.",
        }}
      />,
    );
    expect(screen.getByText("Not covered.")).toBeInTheDocument();
    rerender(
      <AnswerPanel
        answer={{ ...answer, answer_status: "conflict", claims: [], evidence_refs: [] }}
      />,
    );
    expect(screen.getByText(/Sources disagree/)).toBeInTheDocument();
  });
});

/**
 * Conversation component tests (Phase 1C): both modes structurally supported,
 * honest disabled execution, no fake assistant content.
 */
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ConversationSurface } from "./ConversationSurface";
import { MessageComposer } from "./MessageComposer";
import { MessageList } from "./MessageList";
import type { ConversationMeta } from "./types";

const orchestrated: ConversationMeta = {
  id: "c1",
  mode: { kind: "orchestrated" },
  title: "Test",
  createdAt: "2026-11-19T10:00:00Z",
};

const direct: ConversationMeta = {
  id: "c2",
  mode: { kind: "direct", agentId: "verification" },
  title: "Test",
  createdAt: "2026-11-19T10:00:00Z",
};

describe("ConversationSurface", () => {
  it("distinguishes orchestrated mode", () => {
    render(
      <ConversationSurface
        conversation={orchestrated}
        messages={[]}
        onSend={() => {}}
        executionAvailable={false}
      />,
    );
    expect(screen.getByText("MNEMOS Orchestrator")).toBeInTheDocument();
    expect(screen.getByText("Orchestrated")).toBeInTheDocument();
    expect(screen.getByText("not operational yet")).toBeInTheDocument();
  });

  it("distinguishes direct specialist mode", () => {
    render(
      <ConversationSurface
        conversation={direct}
        messages={[]}
        onSend={() => {}}
        executionAvailable={false}
      />,
    );
    expect(screen.getByText("Evidence Verification Specialist")).toBeInTheDocument();
    expect(screen.getByText("Direct specialist")).toBeInTheDocument();
  });

  it("shows an honest empty state, never fake messages", () => {
    render(
      <ConversationSurface
        conversation={orchestrated}
        messages={[]}
        onSend={() => {}}
        executionAvailable={false}
      />,
    );
    expect(screen.getByText("No messages yet")).toBeInTheDocument();
  });
});

describe("MessageComposer", () => {
  it("is disabled with an explanation until execution exists", () => {
    render(<MessageComposer onSend={() => {}} executionAvailable={false} />);
    expect(screen.getByRole("textbox")).toBeDisabled();
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
    expect(screen.getByRole("note")).toHaveTextContent(/not configured/);
  });

  it("sends trimmed text when execution is available", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<MessageComposer onSend={onSend} executionAvailable />);
    await user.type(screen.getByRole("textbox"), "  hello world  ");
    await user.click(screen.getByRole("button", { name: "Send" }));
    expect(onSend).toHaveBeenCalledWith("hello world");
    expect(screen.getByRole("textbox")).toHaveValue("");
  });

  it("does not send empty input", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(<MessageComposer onSend={onSend} executionAvailable />);
    await user.click(screen.getByRole("button", { name: "Send" }));
    expect(onSend).not.toHaveBeenCalled();
  });
});

describe("MessageList", () => {
  it("renders user and assistant messages with evidence placeholders", () => {
    render(
      <MessageList
        messages={[
          {
            id: "m1",
            role: "user",
            content: "What is the deadline?",
            createdAt: "2026-11-19T10:00:00Z",
          },
          {
            id: "m2",
            role: "assistant",
            content: "The deadline is Friday.",
            createdAt: "2026-11-19T10:00:05Z",
            verification: "supported",
            evidence: [{ refId: "ev1", sourceFilename: "syllabus.pdf", pageLabel: "p. 2" }],
          },
        ]}
      />,
    );
    expect(screen.getByText("What is the deadline?")).toBeInTheDocument();
    expect(screen.getByText("The deadline is Friday.")).toBeInTheDocument();
    expect(screen.getByText("syllabus.pdf · p. 2")).toBeInTheDocument();
    expect(screen.getByText("supported")).toBeInTheDocument();
  });
});

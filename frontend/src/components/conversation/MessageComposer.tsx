/**
 * Message composer (Stage 4 cleanup, gap G13).
 *
 * `executionAvailable` gates sending when the backend/model is genuinely
 * unavailable; the caller supplies an honest, current reason. The stale
 * "arrives in Phase 3" default was removed — execution IS implemented.
 */
import { useState } from "react";
import type { FormEvent, KeyboardEvent } from "react";

import { Button } from "../ui/Button";
import styles from "./MessageComposer.module.css";

interface MessageComposerProps {
  onSend: (text: string) => void;
  executionAvailable: boolean;
  disabledReason?: string;
  placeholder?: string;
}

export function MessageComposer({
  onSend,
  executionAvailable,
  disabledReason = "Sending is unavailable: the model provider is not configured.",
  placeholder = "Ask about your knowledge…",
}: MessageComposerProps) {
  const [text, setText] = useState("");

  const submit = (event?: FormEvent) => {
    event?.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || !executionAvailable) return;
    onSend(trimmed);
    setText("");
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  };

  return (
    <form onSubmit={submit}>
      <div className={styles.composer}>
        <label className="sr-only" htmlFor="composer-input">
          Message
        </label>
        <textarea
          id="composer-input"
          className={styles.input}
          rows={1}
          value={text}
          placeholder={placeholder}
          disabled={!executionAvailable}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={onKeyDown}
        />
        <Button type="submit" disabled={!executionAvailable || text.trim().length === 0}>
          Send
        </Button>
      </div>
      {!executionAvailable && (
        <p className={styles.note} role="note">
          {disabledReason}
        </p>
      )}
    </form>
  );
}

/**
 * Message composer (Phase 1C).
 *
 * `executionAvailable` gates sending: until conversation execution exists
 * (Phase 3), the composer is visibly disabled with an honest explanation.
 * The component itself is fully functional for when execution arrives.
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
  disabledReason = "Conversation execution arrives in Phase 3. No model responses are generated yet.",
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

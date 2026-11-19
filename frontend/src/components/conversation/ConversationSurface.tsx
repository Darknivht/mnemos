/**
 * Conversation surface (Phase 1C): header + message list + composer wired
 * together for both modes. Execution is honestly unavailable in Phase 1.
 */
import { ConversationHeader } from "./ConversationHeader";
import { MessageComposer } from "./MessageComposer";
import { MessageList } from "./MessageList";
import type { ConversationMeta, ConversationMessage } from "./types";
import styles from "./ConversationSurface.module.css";

interface ConversationSurfaceProps {
  conversation: ConversationMeta;
  messages: ConversationMessage[];
  onSend: (text: string) => void;
  executionAvailable: boolean;
}

export function ConversationSurface({
  conversation,
  messages,
  onSend,
  executionAvailable,
}: ConversationSurfaceProps) {
  return (
    <section className={styles.surface} aria-label="Conversation">
      <ConversationHeader conversation={conversation} />
      <MessageList messages={messages} />
      <MessageComposer onSend={onSend} executionAvailable={executionAvailable} />
    </section>
  );
}

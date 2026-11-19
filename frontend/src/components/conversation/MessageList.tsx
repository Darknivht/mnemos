/**
 * Message list (Phase 1C): renders real messages only. An empty conversation
 * shows an honest empty state — never fabricated assistant content.
 */
import { Badge } from "../ui/Badge";
import { EmptyState } from "../ui/EmptyState";
import styles from "./MessageList.module.css";
import type { ConversationMessage } from "./types";

function formatTime(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? ""
    : date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function MessageList({ messages }: { messages: ConversationMessage[] }) {
  if (messages.length === 0) {
    return (
      <div className={styles.list}>
        <EmptyState
          title="No messages yet"
          description="Conversation execution arrives in a later phase. Messages you send will appear here; assistant responses are not generated yet."
        />
      </div>
    );
  }
  return (
    <ol className={styles.list} aria-label="Conversation messages">
      {messages.map((message) => (
        <li
          key={message.id}
          className={`${styles.message} ${message.role === "user" ? styles.user : styles.assistant}`}
        >
          <div className={styles.bubble}>{message.content}</div>
          <div className={styles.meta}>
            <span>{message.role === "user" ? "You" : "Assistant"}</span>
            <span aria-hidden="true">·</span>
            <time dateTime={message.createdAt}>{formatTime(message.createdAt)}</time>
            {message.verification && (
              <Badge
                tone={
                  message.verification === "supported"
                    ? "success"
                    : message.verification === "unsupported"
                      ? "danger"
                      : "warning"
                }
              >
                {message.verification.replace("_", " ")}
              </Badge>
            )}
          </div>
          {message.role === "assistant" && (
            <div className={styles.evidence}>
              {message.evidence && message.evidence.length > 0 ? (
                message.evidence.map((ref) => (
                  <span key={ref.refId} className={styles.evidencePlaceholder}>
                    {ref.sourceFilename ?? ref.refId}
                    {ref.pageLabel ? ` · ${ref.pageLabel}` : ""}
                  </span>
                ))
              ) : (
                <span className={styles.evidencePlaceholder}>
                  Evidence display arrives with retrieval (Phase 2+)
                </span>
              )}
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}

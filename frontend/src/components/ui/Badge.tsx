import type { ReactNode } from "react";

import styles from "./Badge.module.css";

type Tone = "neutral" | "success" | "warning" | "danger" | "accent";

/** Status indicator. Tones map to semantic tokens, never arbitrary colours. */
export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`${styles.badge} ${styles[tone]}`}>{children}</span>;
}

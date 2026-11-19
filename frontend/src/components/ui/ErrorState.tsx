import { Button } from "./Button";
import styles from "./ErrorState.module.css";

interface ErrorStateProps {
  message: string;
  code?: string;
  onRetry?: () => void;
}

/** Stated failure with optional retry — never a silent blank region. */
export function ErrorState({ message, code, onRetry }: ErrorStateProps) {
  return (
    <div className={styles.banner} role="alert">
      <h3 className={styles.title}>Something went wrong</h3>
      <p className={styles.message}>{message}</p>
      {code && <span className={styles.meta}>Error code: {code}</span>}
      {onRetry && (
        <div>
          <Button variant="secondary" onClick={onRetry}>
            Try again
          </Button>
        </div>
      )}
    </div>
  );
}

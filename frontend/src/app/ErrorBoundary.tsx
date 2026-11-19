/**
 * Top-level error boundary: a render crash becomes a stated, recoverable
 * error state — never a blank page (NFR-006).
 */
import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Structured, non-sensitive: message + component stack only.
    console.error("MNEMOS render error:", error.message, info.componentStack);
  }

  private readonly handleReload = () => {
    window.location.reload();
  };

  render(): ReactNode {
    if (this.state.error) {
      return (
        <main role="alert" style={{ maxWidth: 480, margin: "4rem auto", padding: "0 1rem" }}>
          <h1>Something went wrong</h1>
          <p>The interface hit an unexpected error. Your data is not affected.</p>
          <button type="button" onClick={this.handleReload}>
            Reload application
          </button>
        </main>
      );
    }
    return this.props.children;
  }
}

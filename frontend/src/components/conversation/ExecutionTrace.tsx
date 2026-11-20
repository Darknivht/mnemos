/**
 * Execution trace panel (Stage 3): renders REAL delegation steps from the
 * persisted interaction trace. No fabricated activity — every row is a
 * recorded backend step with its actual status and duration.
 */
import { Check, Minus, X } from "lucide-react";
import { useState } from "react";

import { config } from "../../config";
import { ApiClient } from "../../lib/api";
import type { TraceResponse } from "../../lib/insightsApi";
import { InsightsApi } from "../../lib/insightsApi";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Spinner } from "../ui/Spinner";

const client = new ApiClient(config.apiBasePath);

export function ExecutionTrace({ interactionId, token }: { interactionId: string; token: string }) {
  const [trace, setTrace] = useState<TraceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setTrace(await new InsightsApi(client, token).trace(interactionId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load trace.");
    } finally {
      setLoading(false);
    }
  };

  if (!trace) {
    return (
      <div>
        <Button variant="ghost" onClick={() => void load()} disabled={loading}>
          {loading ? "Loading trace…" : "View execution trace"}
        </Button>
        {error && (
          <p style={{ fontSize: "var(--text-xs)", color: "var(--color-danger)" }}>{error}</p>
        )}
        {loading && <Spinner label="Loading execution steps…" />}
      </div>
    );
  }

  return (
    <section
      aria-label="Execution trace"
      style={{ display: "flex", flexDirection: "column", gap: "var(--space-2)" }}
    >
      <div
        style={{ display: "flex", gap: "var(--space-2)", alignItems: "center", flexWrap: "wrap" }}
      >
        <Badge tone="accent">execution trace</Badge>
        {trace.interaction.duration_ms !== null && (
          <Badge tone="neutral">{trace.interaction.duration_ms} ms total</Badge>
        )}
        <Button variant="ghost" onClick={() => setTrace(null)}>
          Hide
        </Button>
      </div>
      <ol
        style={{
          margin: 0,
          padding: 0,
          listStyle: "none",
          display: "flex",
          flexDirection: "column",
          gap: "var(--space-1)",
        }}
      >
        {trace.steps.map((step) => (
          <li
            key={step.id}
            style={{
              display: "flex",
              alignItems: "center",
              gap: "var(--space-2)",
              padding: "var(--space-2) var(--space-3)",
              border: "1px solid var(--color-border)",
              borderRadius: "var(--radius-sm)",
              fontSize: "var(--text-xs)",
              background: "var(--color-surface)",
            }}
          >
            {step.status === "ok" && <Check size={14} style={{ color: "var(--color-success)" }} />}
            {step.status === "error" && <X size={14} style={{ color: "var(--color-danger)" }} />}
            {step.status === "skipped" && (
              <Minus size={14} style={{ color: "var(--color-text-muted)" }} />
            )}
            <strong>{step.component}</strong>
            <span style={{ color: "var(--color-text-secondary)" }}>{step.operation}</span>
            {step.model_id && <Badge tone="neutral">{step.model_id}</Badge>}
            {step.error_code && <Badge tone="danger">{step.error_code}</Badge>}
            {step.duration_ms !== null && (
              <span style={{ marginLeft: "auto", color: "var(--color-text-muted)" }}>
                {step.duration_ms} ms
              </span>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

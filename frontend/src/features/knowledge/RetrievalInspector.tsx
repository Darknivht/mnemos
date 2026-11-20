/**
 * Retrieval inspector (Stage 3, gap G8): submit a query to the REAL retrieval
 * API and inspect ranked evidence with provenance. Shows the honest
 * insufficient-evidence outcome when nothing meets the relevance floor.
 */
import { useState } from "react";
import type { FormEvent } from "react";

import { config } from "../../config";
import { ApiClient } from "../../lib/api";
import { InsightsApi, type RetrievalResponse } from "../../lib/insightsApi";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { Spinner } from "../../components/ui/Spinner";

const client = new ApiClient(config.apiBasePath);

export function RetrievalInspector({ workspaceId, token }: { workspaceId: string; token: string }) {
  const [query, setQuery] = useState("");
  const [includeSuperseded, setIncludeSuperseded] = useState(false);
  const [result, setResult] = useState<RetrievalResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!query.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      setResult(
        await new InsightsApi(client, token).retrieve(workspaceId, query.trim(), includeSuperseded),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retrieval failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section
      aria-label="Retrieval inspector"
      style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}
    >
      <form
        onSubmit={submit}
        style={{ display: "flex", gap: "var(--space-2)", flexWrap: "wrap", alignItems: "center" }}
      >
        <label className="sr-only" htmlFor="retrieval-query">
          Search query
        </label>
        <input
          id="retrieval-query"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search your knowledge (semantic + exact match)…"
          style={{
            flex: 1,
            minWidth: 220,
            minHeight: "var(--touch-target)",
            padding: "var(--space-2) var(--space-3)",
            border: "1px solid var(--color-border-strong)",
            borderRadius: "var(--radius-md)",
            background: "var(--color-surface)",
            color: "var(--color-text)",
            fontSize: "var(--text-sm)",
          }}
        />
        <label
          style={{
            display: "inline-flex",
            gap: 6,
            alignItems: "center",
            fontSize: "var(--text-xs)",
            color: "var(--color-text-secondary)",
          }}
        >
          <input
            type="checkbox"
            checked={includeSuperseded}
            onChange={(e) => setIncludeSuperseded(e.target.checked)}
          />
          include historical
        </label>
        <Button type="submit" disabled={loading || !query.trim()}>
          {loading ? "Searching…" : "Search"}
        </Button>
      </form>

      {loading && <Spinner label="Retrieving evidence…" />}
      {error && <ErrorState message={error} />}
      {result && result.results.length === 0 && (
        <EmptyState
          title="Insufficient evidence"
          description={result.empty_reason ?? "No passages met the relevance floor for this query."}
        />
      )}
      {result && result.results.length > 0 && (
        <>
          <p style={{ fontSize: "var(--text-xs)", color: "var(--color-text-muted)", margin: 0 }}>
            {result.searched.chunks_considered} candidates considered · {result.searched.strategy} ·
            scores are ranking signals, not proof of support.
          </p>
          <ol
            style={{
              margin: 0,
              padding: 0,
              listStyle: "none",
              display: "flex",
              flexDirection: "column",
              gap: "var(--space-2)",
            }}
          >
            {result.results.map((passage) => (
              <li
                key={passage.evidence.chunk_id}
                style={{
                  padding: "var(--space-3) var(--space-4)",
                  border: "1px solid var(--color-border)",
                  borderRadius: "var(--radius-md)",
                  background: "var(--color-surface)",
                  display: "flex",
                  flexDirection: "column",
                  gap: "var(--space-1)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    gap: "var(--space-2)",
                    alignItems: "center",
                    flexWrap: "wrap",
                  }}
                >
                  <Badge tone="accent">#{passage.combined_rank}</Badge>
                  <strong style={{ fontSize: "var(--text-sm)" }}>
                    {passage.evidence.source_title}
                  </strong>
                  <span style={{ fontSize: "var(--text-xs)", color: "var(--color-text-muted)" }}>
                    v{passage.evidence.version_number} ·{" "}
                    {passage.evidence.location.page_label ??
                      `chars ${passage.evidence.location.start_offset}–${passage.evidence.location.end_offset}`}
                  </span>
                  <Badge
                    tone={
                      passage.evidence.revision_status_at_retrieval === "current"
                        ? "success"
                        : "neutral"
                    }
                  >
                    {passage.evidence.revision_status_at_retrieval}
                  </Badge>
                </div>
                <p
                  style={{
                    margin: 0,
                    fontSize: "var(--text-sm)",
                    color: "var(--color-text-secondary)",
                    whiteSpace: "pre-wrap",
                  }}
                >
                  {passage.content}
                </p>
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  );
}

/**
 * First-run onboarding (Stage 4, gap G11): guides a new user through the
 * actual product steps. Shown once per account (localStorage flag); every
 * action links to a real, implemented screen. Dismissible.
 */
import { BookOpen, GitBranch, MessagesSquare, ScanSearch, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { Button } from "../../components/ui/Button";

const STORAGE_KEY = "mnemos.onboarding.dismissed";

const STEPS = [
  {
    icon: BookOpen,
    title: "Add your knowledge",
    text: "Upload a document or write a note. Every source is versioned and indexed with full provenance.",
    to: "/app/workspace",
    action: "Open workspace",
  },
  {
    icon: MessagesSquare,
    title: "Ask the orchestrator",
    text: "Ask a question. MNEMOS retrieves evidence, generates claims and verifies each one separately.",
    to: "/app/conversations",
    action: "Start asking",
  },
  {
    icon: ScanSearch,
    title: "Inspect the evidence",
    text: "Open any answer's claims to see the exact passage, version and location that supports it.",
    to: "/app/sources",
    action: "View sources",
  },
  {
    icon: GitBranch,
    title: "Correct and track memory",
    text: "Fix outdated facts. Corrections create new versions; history is preserved, conflicts surfaced.",
    to: "/app/memory",
    action: "Open memory",
  },
];

export function Onboarding() {
  const [dismissed, setDismissed] = useState(
    () => window.localStorage.getItem(STORAGE_KEY) === "1",
  );

  if (dismissed) return null;

  const dismiss = () => {
    window.localStorage.setItem(STORAGE_KEY, "1");
    setDismissed(true);
  };

  return (
    <section
      aria-label="Getting started"
      style={{
        border: "1px solid var(--color-border)",
        borderRadius: "var(--radius-lg)",
        background: "var(--color-surface)",
        padding: "var(--space-5)",
        marginBottom: "var(--space-6)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          gap: "var(--space-3)",
        }}
      >
        <div>
          <h2 style={{ margin: 0, fontSize: "var(--text-lg)" }}>Welcome to MNEMOS</h2>
          <p
            style={{
              margin: "var(--space-1) 0 0",
              fontSize: "var(--text-sm)",
              color: "var(--color-text-secondary)",
            }}
          >
            Four steps to your first evidence-backed answer.
          </p>
        </div>
        <button
          type="button"
          aria-label="Dismiss onboarding"
          onClick={dismiss}
          style={{
            border: "none",
            background: "transparent",
            color: "var(--color-text-muted)",
            display: "inline-flex",
            padding: 4,
          }}
        >
          <X size={18} />
        </button>
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
          gap: "var(--space-3)",
          marginTop: "var(--space-4)",
        }}
      >
        {STEPS.map((step, i) => (
          <div
            key={step.title}
            style={{
              padding: "var(--space-4)",
              border: "1px solid var(--color-border)",
              borderRadius: "var(--radius-md)",
              display: "flex",
              flexDirection: "column",
              gap: "var(--space-2)",
            }}
          >
            <span
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "var(--space-2)",
                color: "var(--color-accent)",
              }}
            >
              <step.icon size={18} />
              <strong style={{ fontSize: "var(--text-sm)", color: "var(--color-text)" }}>
                {i + 1}. {step.title}
              </strong>
            </span>
            <p
              style={{
                margin: 0,
                fontSize: "var(--text-xs)",
                color: "var(--color-text-secondary)",
                flex: 1,
              }}
            >
              {step.text}
            </p>
            <Link to={step.to} style={{ textDecoration: "none" }}>
              <Button variant="secondary">{step.action}</Button>
            </Link>
          </div>
        ))}
      </div>
    </section>
  );
}

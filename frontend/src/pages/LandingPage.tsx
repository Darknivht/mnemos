/**
 * Public landing page (Redesign Stage B).
 *
 * Communicates the actual research product: provenance-aware personal
 * knowledge with evidence-backed answers and revision-aware memory.
 * The interactive demonstration is clearly labelled as illustrative —
 * it is NOT live backend execution. All claims match implemented features.
 */
import {
  Archive,
  ArrowRight,
  BookOpen,
  Check,
  FileText,
  GitBranch,
  Layers,
  Network,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Workflow,
} from "lucide-react";
import { lazy, Suspense, useState } from "react";
import { Link } from "react-router-dom";

import { Wordmark } from "../components/brand/Logo";
import { LandingNav } from "../components/landing/LandingNav";
import { Reveal, Spotlight, Tilt } from "../components/motion";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Spinner } from "../components/ui/Spinner";
import styles from "./LandingPage.module.css";

const KnowledgeScene = lazy(() => import("../components/three/KnowledgeScene"));

const DEMO_STEPS = [
  {
    title: "A document enters the workspace",
    desc: "PDF, Markdown, text or a note — validated and stored privately.",
    panel: {
      heading: "lecture_04.pdf",
      lines: [
        "Validated · 1.2 MiB · text-based PDF",
        "Original stored in a private, owner-scoped bucket",
        "Status: extracting → chunking → indexing → ready",
      ],
    },
  },
  {
    title: "Knowledge is indexed with provenance",
    desc: "Every passage keeps its source, version and exact location.",
    panel: {
      heading: "Chunk #14 · version 2",
      lines: [
        "Source: lecture_04.pdf · page 7",
        "Offsets 4212–4630 · captured 10:22",
        "Embedded locally · model id recorded",
      ],
    },
  },
  {
    title: "Retrieval finds the evidence",
    desc: "Semantic + lexical search, fused and scoped to your workspace.",
    panel: {
      heading: "Query: “When is the submission deadline?”",
      lines: [
        "Hybrid ranking: cosine similarity + full-text match",
        "Superseded passages excluded by default",
        "8 passages selected · relevance floor applied",
      ],
    },
  },
  {
    title: "The orchestrator coordinates specialists",
    desc: "A fixed, deterministic sequence — never model-chosen routing.",
    panel: {
      heading: "Execution trace",
      lines: [
        "validate → retrieve → generate → verify",
        "Each step validated against its schema",
        "Model id, settings and usage recorded",
      ],
    },
  },
  {
    title: "An answer appears with sources",
    desc: "Every claim cites a real passage you can open.",
    panel: {
      heading: "“The deadline is 12 December 2026.”",
      lines: [
        "Claim c1 · supported · syllabus.pdf v2, p. 3",
        "Verification is a separate model call",
        "Unsupported claims are marked, never hidden",
      ],
    },
  },
  {
    title: "A memory revision is recorded",
    desc: "Corrections create new versions; history is never erased.",
    panel: {
      heading: "Correction applied",
      lines: [
        "New version 3 created · old chunk superseded",
        "Explicit revision link · origin: user correction",
        "Historical answers remain explainable",
      ],
    },
  },
];

const AGENT_CARDS = [
  {
    icon: Workflow,
    color: "var(--color-node-agent)",
    name: "MNEMOS Orchestrator",
    role: "Coordinator",
    desc: "Routes each request through a fixed sequence, validates every structured output and assembles the response with its evidence and status.",
  },
  {
    icon: ScanSearch,
    color: "var(--color-node-document)",
    name: "Retrieval Specialist",
    role: "Evidence finder",
    desc: "Hybrid semantic + lexical search scoped to your workspace, returning ranked passages with exact provenance and revision status.",
  },
  {
    icon: Archive,
    color: "var(--color-node-note)",
    name: "Memory Management",
    role: "Knowledge custodian",
    desc: "Records corrections as new versions, enforces status transitions and keeps history reconstructable — nothing is silently overwritten.",
  },
  {
    icon: ShieldCheck,
    color: "var(--color-node-evidence)",
    name: "Evidence Verification",
    role: "Support assessor",
    desc: "Judges each claim against the actual stored passages in a separate call, and reports conflicts with both sides instead of choosing.",
  },
];

export default function LandingPage() {
  const [step, setStep] = useState(0);
  const active = DEMO_STEPS[step] ?? DEMO_STEPS[0]!;

  return (
    <div className={styles.page}>
      <LandingNav />
      <main>
        {/* HERO */}
        <section className={styles.hero}>
          <div className={styles.heroCopy}>
            <Reveal>
              <span className="eyebrow">
                <Sparkles size={14} /> Provenance-aware knowledge intelligence
              </span>
            </Reveal>
            <Reveal delay={0.08}>
              <h1 className={styles.heroTitle}>
                Your knowledge deserves more than a{" "}
                <span className={styles.heroAccent}>search bar.</span>
              </h1>
            </Reveal>
            <Reveal delay={0.16}>
              <p className={styles.heroSub}>
                MNEMOS is a personal knowledge and memory system that answers from your own
                documents — with every claim linked to the exact passage, version and location that
                supports it. Revisions are tracked. Conflicts are surfaced. Nothing is invented.
              </p>
            </Reveal>
            <Reveal delay={0.24}>
              <div className={styles.heroCtas}>
                <Link to="/signin" style={{ textDecoration: "none" }}>
                  <Button size="lg">
                    Start your workspace <ArrowRight size={18} />
                  </Button>
                </Link>
                <a href="#product" style={{ textDecoration: "none" }}>
                  <Button size="lg" variant="secondary">
                    See how it works
                  </Button>
                </a>
              </div>
            </Reveal>
            <Reveal delay={0.32}>
              <p className={styles.heroNote}>
                Evidence-backed answers · revision-aware memory · specialist agents · configurable
                models via OpenRouter
              </p>
            </Reveal>
          </div>

          <Reveal delay={0.2} className={styles.heroVisual}>
            <Tilt max={3}>
              <Suspense fallback={<Spinner label="Loading visualization…" />}>
                <KnowledgeScene height={460} />
              </Suspense>
            </Tilt>
            <span className={styles.visualLabel}>
              Illustrative brand visualization — documents, notes, evidence and agents around a
              memory core.
            </span>
          </Reveal>
        </section>

        {/* PRODUCT DEMONSTRATION */}
        <section className={styles.section} id="product">
          <Reveal className={styles.sectionHead}>
            <span className="eyebrow">
              <Layers size={14} /> The pipeline
            </span>
            <h2 className={styles.sectionTitle}>From document to verified answer</h2>
            <p className={styles.sectionSub}>
              Walk through the actual MNEMOS lifecycle. This demonstration is illustrative — the
              live system runs the same deterministic pipeline on your own knowledge.
            </p>
          </Reveal>
          <div className={styles.demo}>
            <Reveal className={styles.demoSteps}>
              {DEMO_STEPS.map((s, i) => (
                <button
                  key={s.title}
                  type="button"
                  className={`${styles.demoStep} ${i === step ? styles.demoStepActive : ""}`}
                  onClick={() => setStep(i)}
                  aria-pressed={i === step}
                >
                  <span className={styles.demoStepNum}>{i + 1}</span>
                  <span>
                    <span className={styles.demoStepTitle}>{s.title}</span>
                    <span className={styles.demoStepDesc}>{s.desc}</span>
                  </span>
                </button>
              ))}
            </Reveal>
            <Reveal delay={0.1}>
              <Spotlight className={styles.demoPanel}>
                <span className={styles.demoBadge}>
                  <Sparkles size={12} /> Illustrative demonstration — not live execution
                </span>
                <h3 style={{ marginBottom: "var(--space-4)" }}>{active.panel.heading}</h3>
                <ul className={styles.featureList}>
                  {active.panel.lines.map((line) => (
                    <li key={line}>
                      <Check size={16} /> {line}
                    </li>
                  ))}
                </ul>
              </Spotlight>
            </Reveal>
          </div>
        </section>

        {/* FEATURE SECTIONS — varied layouts */}
        <section className={styles.section} id="features">
          <div className={styles.featureRow}>
            <Reveal>
              <span className="eyebrow">
                <BookOpen size={14} /> Personal knowledge workspace
              </span>
              <h2 className={styles.sectionTitle}>Your corpus, under your control</h2>
              <p className={styles.sectionSub}>
                Deposit documents and notes into private workspaces. Every source is versioned,
                every passage traceable. Nothing leaves your boundary without your request.
              </p>
              <ul className={styles.featureList}>
                <li>
                  <Check size={16} /> PDF, Markdown, text and notes — validated, never executed
                </li>
                <li>
                  <Check size={16} /> Private storage with row-level security
                </li>
                <li>
                  <Check size={16} /> Explicit processing states, honest failures
                </li>
              </ul>
            </Reveal>
            <Reveal delay={0.1} className={styles.featureVisual}>
              <Spotlight>
                <div style={{ display: "flex", flexDirection: "column", gap: "var(--space-3)" }}>
                  {[
                    "lecture_04.pdf · ready · v2",
                    "research_notes.md · ready · v1",
                    "deadline note · ready · v1",
                  ].map((s) => (
                    <div
                      key={s}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "var(--space-3)",
                        padding: "var(--space-3)",
                        border: "1px solid var(--color-border)",
                        borderRadius: "var(--radius-md)",
                      }}
                    >
                      <FileText size={18} style={{ color: "var(--color-accent)" }} />
                      <span style={{ fontSize: "var(--text-sm)" }}>{s}</span>
                    </div>
                  ))}
                </div>
              </Spotlight>
            </Reveal>
          </div>

          <div className={`${styles.featureRow} ${styles.featureRowReverse}`}>
            <Reveal>
              <span className="eyebrow">
                <ScanSearch size={14} /> Intelligent retrieval
              </span>
              <h2 className={styles.sectionTitle}>Finds what you meant, and what you typed</h2>
              <p className={styles.sectionSub}>
                Semantic similarity alone misses course codes, dates and reference numbers. MNEMOS
                fuses vector search with exact lexical matching — then ranks honestly.
              </p>
              <ul className={styles.featureList}>
                <li>
                  <Check size={16} /> Reciprocal rank fusion over two signals
                </li>
                <li>
                  <Check size={16} /> Exact names, dates and identifiers matched
                </li>
                <li>
                  <Check size={16} /> Scores are ranking signals — never proof of support
                </li>
              </ul>
            </Reveal>
            <Reveal delay={0.1} className={styles.featureVisual}>
              <Spotlight>
                <div
                  style={{
                    fontFamily: "var(--font-mono)",
                    fontSize: "var(--text-sm)",
                    display: "flex",
                    flexDirection: "column",
                    gap: "var(--space-2)",
                  }}
                >
                  <div style={{ color: "var(--color-text-muted)" }}>
                    query: “PRJ-2026-0142 deadline”
                  </div>
                  <div>semantic · cosine 0.81 → chunk #14</div>
                  <div>lexical · exact match → chunk #14</div>
                  <div style={{ color: "var(--color-accent)" }}>
                    RRF fused rank 1 · evidence attached
                  </div>
                </div>
              </Spotlight>
            </Reveal>
          </div>
        </section>

        {/* AGENTS */}
        <section className={styles.section} id="agents">
          <Reveal className={styles.sectionHead}>
            <span className="eyebrow">
              <Network size={14} /> Specialist agents
            </span>
            <h2 className={styles.sectionTitle}>Four components. One deterministic workflow.</h2>
            <p className={styles.sectionSub}>
              Exactly one orchestrator and three specialists — no agent sprawl. Control flow is
              application code; models interpret evidence, they never choose the route.
            </p>
          </Reveal>
          <div className={styles.agentGrid}>
            {AGENT_CARDS.map((agent, i) => (
              <Reveal key={agent.name} delay={i * 0.08}>
                <Spotlight className={styles.agentCard}>
                  <span
                    className={styles.agentIcon}
                    style={{ background: "var(--color-surface-subtle)", color: agent.color }}
                  >
                    <agent.icon size={22} />
                  </span>
                  <h3 className={styles.agentName}>{agent.name}</h3>
                  <div className={styles.agentRole}>{agent.role}</div>
                  <p className={styles.agentDesc}>{agent.desc}</p>
                </Spotlight>
              </Reveal>
            ))}
          </div>
        </section>

        {/* EVIDENCE / TRUST */}
        <section className={styles.section} id="evidence">
          <Reveal className={styles.sectionHead}>
            <span className="eyebrow">
              <ShieldCheck size={14} /> Evidence & provenance
            </span>
            <h2 className={styles.sectionTitle}>A citation is not enough. Support is verified.</h2>
            <p className={styles.sectionSub}>
              This is the research contribution: every claim is checked against the actual stored
              passage in a separate verification step. Similarity is never presented as proof.
            </p>
          </Reveal>
          <Reveal>
            <div className={styles.evidenceCard}>
              <div className={styles.evidenceClaim}>
                <span style={{ fontWeight: 600 }}>
                  “The submission deadline is 12 December 2026.”
                </span>
                <Badge tone="success">supported</Badge>
              </div>
              <div className={styles.evidencePassage}>
                “…the final project submission deadline is now 12 December 2026, replacing the
                earlier 5 December date…”
              </div>
              <div className={styles.evidenceMeta}>
                syllabus.pdf · version 2 · page 3 · offsets 4212–4630 · status at retrieval: current
              </div>
            </div>
          </Reveal>
          <Reveal delay={0.1}>
            <ul className={styles.featureList} style={{ marginTop: "var(--space-5)" }}>
              <li>
                <Check size={16} /> Original sources and document versions preserved
              </li>
              <li>
                <Check size={16} /> Exact source locations — page or character offsets
              </li>
              <li>
                <Check size={16} /> Claim-level verdicts: supported, partial, unsupported,
                contradicted
              </li>
              <li>
                <Check size={16} /> Insufficient evidence is stated, never fabricated
              </li>
            </ul>
          </Reveal>
        </section>

        {/* MEMORY */}
        <section className={styles.section} id="memory">
          <div className={styles.featureRow}>
            <Reveal>
              <span className="eyebrow">
                <GitBranch size={14} /> Revision-aware memory
              </span>
              <h2 className={styles.sectionTitle}>Knowledge changes. History survives.</h2>
              <p className={styles.sectionSub}>
                Corrections create new versions and explicit revision links. Superseded facts are
                excluded from ordinary answers but remain reachable — so past answers stay
                explainable.
              </p>
              <ul className={styles.featureList}>
                <li>
                  <Check size={16} /> Current, old, superseded and disputed states
                </li>
                <li>
                  <Check size={16} /> Conflicts reported with both sources, never auto-resolved
                </li>
                <li>
                  <Check size={16} /> User corrections are explicit and traceable
                </li>
              </ul>
            </Reveal>
            <Reveal delay={0.1} className={styles.featureVisual}>
              <div className={styles.timeline}>
                <div className={styles.timelineItem}>
                  <p className={styles.timelineTitle}>Deadline: 12 December 2026</p>
                  <span className={styles.timelineMeta}>current · version 3 · user correction</span>
                </div>
                <div className={`${styles.timelineItem} ${styles.timelineItemSuperseded}`}>
                  <p className={styles.timelineTitle}>Deadline: 5 December 2026</p>
                  <span className={styles.timelineMeta}>
                    superseded · version 1 · linked to successor
                  </span>
                </div>
              </div>
            </Reveal>
          </div>
        </section>

        {/* CTA */}
        <section className={styles.cta}>
          <Reveal>
            <h2 className={styles.ctaTitle}>Build a memory you can trust.</h2>
            <p className={styles.ctaSub}>
              Start with your own documents. Ask questions. Inspect the evidence. Correct the
              record. MNEMOS keeps the history honest.
            </p>
            <Link to="/signin" style={{ textDecoration: "none" }}>
              <Button size="lg">
                Get started <ArrowRight size={18} />
              </Button>
            </Link>
          </Reveal>
        </section>
      </main>

      {/* FOOTER */}
      <footer className={styles.footer}>
        <div className={styles.footerInner}>
          <Wordmark />
          <nav className={styles.footerLinks} aria-label="Footer">
            <a className={styles.footerLink} href="#product">
              Product
            </a>
            <a className={styles.footerLink} href="#agents">
              Agents
            </a>
            <a className={styles.footerLink} href="#evidence">
              Evidence
            </a>
            <Link className={styles.footerLink} to="/signin">
              Sign in
            </Link>
          </nav>
          <span className={styles.footerNote}>
            MNEMOS — provenance-aware personal knowledge. A software engineering research project,
            MAAUN.
          </span>
        </div>
      </footer>
    </div>
  );
}

/**
 * Agent directory (Phase 4B): the four blueprint components with their
 * contracts. Backend implementations exist; live operation requires
 * Supabase + model configuration, which the badge states honestly.
 */
import { Link } from "react-router-dom";

import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { AGENTS } from "../features/agents/agentDirectory";
import styles from "./AgentsPage.module.css";

export default function AgentsPage() {
  return (
    <>
      <PageHeader
        title="Agents"
        description="MNEMOS uses exactly four components: one orchestrator and three specialists. Their responsibilities are defined by the implementation blueprint; talk to them in Conversations (orchestrated or direct mode)."
      />
      <div className={styles.grid}>
        {AGENTS.map((agent) => (
          <article key={agent.id} className={styles.card}>
            <div className={styles.cardHeader}>
              <div>
                <h2 className={styles.name}>{agent.name}</h2>
                <span className={styles.role}>{agent.role}</span>
              </div>
              <Badge tone={agent.implemented ? "success" : "warning"}>
                {agent.implemented ? "implemented" : "planned"} · {agent.plannedPhase}
              </Badge>
            </div>
            <p className={styles.responsibility}>{agent.responsibility}</p>
            <span className={styles.interface}>{agent.interfaceSummary}</span>
            <p className={styles.failure}>On failure: {agent.failureBehaviour}</p>
            <Link to="/app/conversations">
              <Button variant="secondary">
                {agent.id === "orchestrator" ? "Open orchestrator" : "Talk directly"}
              </Button>
            </Link>
          </article>
        ))}
      </div>
      <p className={styles.failure} style={{ marginTop: "1rem" }}>
        Live answers require a connected Supabase project and a configured OpenRouter model
        (docs/SUPABASE.md, docs/OPENROUTER.md). Without them the interface reports the configuration
        state instead of generating answers.
      </p>
    </>
  );
}

/**
 * Agent directory (Phase 1C): the four blueprint components, honestly
 * labelled as planned capabilities. No agent is operational in Phase 1.
 */
import { PageHeader } from "../components/layout/PageHeader";
import { Badge } from "../components/ui/Badge";
import { AGENTS } from "../features/agents/agentDirectory";
import styles from "./AgentsPage.module.css";

export default function AgentsPage() {
  return (
    <>
      <PageHeader
        title="Agents"
        description="MNEMOS uses exactly four components: one orchestrator and three specialists. These are their defined responsibilities from the implementation blueprint — none is operational yet."
      />
      <div className={styles.grid}>
        {AGENTS.map((agent) => (
          <article key={agent.id} className={styles.card}>
            <div className={styles.cardHeader}>
              <div>
                <h2 className={styles.name}>{agent.name}</h2>
                <span className={styles.role}>{agent.role}</span>
              </div>
              <Badge tone="warning">planned · {agent.plannedPhase}</Badge>
            </div>
            <p className={styles.responsibility}>{agent.responsibility}</p>
            <span className={styles.interface}>{agent.interfaceSummary}</span>
            <p className={styles.failure}>On failure: {agent.failureBehaviour}</p>
          </article>
        ))}
      </div>
    </>
  );
}

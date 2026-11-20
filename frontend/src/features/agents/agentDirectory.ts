/**
 * Agent directory data — the four components fixed by the blueprint (§0.3.1,
 * §4.2, §6). Backend implementations exist (Phase 3/4); operational status
 * depends on Supabase + model configuration and is shown honestly in the UI.
 */
export type AgentId = "orchestrator" | "retrieval" | "memory" | "verification";

export interface AgentDefinition {
  id: AgentId;
  name: string;
  role: string;
  responsibility: string;
  interfaceSummary: string;
  failureBehaviour: string;
  implemented: boolean;
  plannedPhase: string;
}

export const AGENTS: AgentDefinition[] = [
  {
    id: "orchestrator",
    name: "MNEMOS Orchestrator",
    role: "Coordinator",
    responsibility:
      "Interprets your request, dispatches retrieval, generation and verification in a fixed application-defined sequence, validates each structured output, and assembles the final response with its evidence and status.",
    interfaceSummary: "request → answer, evidence list, response status",
    failureBehaviour: "Explicit error; never a fabricated partial answer.",
    implemented: true,
    plannedPhase: "implemented (Phase 3/4)",
  },
  {
    id: "retrieval",
    name: "Retrieval Specialist",
    role: "Evidence finder",
    responsibility:
      "Locates relevant passages within your workspace using combined semantic and lexical ranking, attaches evidence references and revision status, and excludes superseded material from ordinary retrieval.",
    interfaceSummary: "query, filters, scope → ranked evidence references",
    failureBehaviour:
      "Returns an explicit empty result rather than silently lowering the relevance floor.",
    implemented: true,
    plannedPhase: "implemented (Phase 2/3)",
  },
  {
    id: "memory",
    name: "Memory Management Specialist",
    role: "Knowledge custodian",
    responsibility:
      "Persists sources, document versions, chunks and corrections; enforces revision status transitions (current, old, superseded); never silently overwrites a previous version; keeps history reconstructable.",
    interfaceSummary: "document or correction → provenance records, status",
    failureBehaviour: "Rejects an invalid write and records the attempt.",
    implemented: true,
    plannedPhase: "implemented (Phase 4)",
  },
  {
    id: "verification",
    name: "Evidence Verification Specialist",
    role: "Support assessor",
    responsibility:
      "Assesses whether each claim is supported by its cited passages in a separate model call, returns supported / unsupported / unclear per claim, and reports candidate conflicts with both sources instead of resolving them.",
    interfaceSummary: "claims + cited passages → per-claim judgement, conflicts",
    failureBehaviour: "Reports inability to verify; never defaults to “supported”.",
    implemented: true,
    plannedPhase: "implemented (Phase 3/4)",
  },
];

export function getAgent(id: string): AgentDefinition | undefined {
  return AGENTS.find((agent) => agent.id === id);
}

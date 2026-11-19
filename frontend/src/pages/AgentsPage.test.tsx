/**
 * Agent directory tests (Phase 1C): exactly four blueprint components,
 * honestly labelled as not implemented.
 */
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AGENTS } from "../features/agents/agentDirectory";
import { renderWithProviders } from "../test/utils";
import AgentsPage from "./AgentsPage";

describe("AgentsPage", () => {
  it("shows exactly the four blueprint components", () => {
    renderWithProviders(<AgentsPage />);
    expect(AGENTS).toHaveLength(4);
    for (const agent of AGENTS) {
      expect(screen.getByText(agent.name)).toBeInTheDocument();
      expect(agent.implemented).toBe(false);
    }
  });

  it("labels every agent as planned, never operational", () => {
    renderWithProviders(<AgentsPage />);
    const planned = screen.getAllByText(/planned ·/);
    expect(planned).toHaveLength(4);
  });
});

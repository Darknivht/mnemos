/**
 * Agent directory tests (Phase 4B): exactly four blueprint components,
 * honestly labelled with implementation status and configuration caveat.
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
    }
  });

  it("labels implementation status honestly", () => {
    renderWithProviders(<AgentsPage />);
    const implemented = screen.getAllByText(/implemented ·/);
    expect(implemented).toHaveLength(4);
    expect(
      screen.getByText(/Live answers require a connected Supabase project/),
    ).toBeInTheDocument();
  });

  it("offers conversation entry points for every agent", () => {
    renderWithProviders(<AgentsPage />);
    expect(screen.getByRole("button", { name: "Open orchestrator" })).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Talk directly" })).toHaveLength(3);
  });
});

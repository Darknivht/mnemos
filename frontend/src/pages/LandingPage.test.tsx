/**
 * Landing page tests (Redesign): identity, honest demonstration labelling,
 * interactive pipeline steps, agent showcase, no fabricated live claims.
 */
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "../test/utils";
import LandingPage from "./LandingPage";

describe("LandingPage", () => {
  it("communicates the product value and identity", () => {
    renderWithProviders(<LandingPage />);
    expect(
      screen.getByRole("heading", { name: /Your knowledge deserves more than a search bar/ }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("MNEMOS").length).toBeGreaterThan(0);
  });

  it("labels the demonstration as illustrative, not live execution", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText(/Illustrative demonstration — not live execution/)).toBeInTheDocument();
  });

  it("switches demonstration steps interactively", async () => {
    const user = userEvent.setup();
    renderWithProviders(<LandingPage />);
    await user.click(screen.getByRole("button", { name: /A memory revision is recorded/ }));
    expect(screen.getByText("Correction applied")).toBeInTheDocument();
  });

  it("shows exactly the four approved agents", () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText("MNEMOS Orchestrator")).toBeInTheDocument();
    expect(screen.getByText("Retrieval Specialist")).toBeInTheDocument();
    expect(screen.getByText("Memory Management")).toBeInTheDocument();
    expect(screen.getByText("Evidence Verification")).toBeInTheDocument();
  });

  it("has working calls to action to sign in", () => {
    renderWithProviders(<LandingPage />);
    const ctas = screen.getAllByRole("link", { name: /Get started|Start your workspace/ });
    expect(ctas.length).toBeGreaterThan(0);
    for (const cta of ctas) {
      expect(cta.getAttribute("href")).toBe("/signin");
    }
  });
});

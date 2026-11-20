/**
 * Memory page tests (Stage 4): honest signed-out state; no fabricated data.
 */
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "../test/utils";
import MemoryPage from "./MemoryPage";

describe("MemoryPage", () => {
  it("states honestly that sign-in is required", () => {
    renderWithProviders(<MemoryPage />);
    expect(screen.getByText("Sign in to view memory")).toBeInTheDocument();
  });
});

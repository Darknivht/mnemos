/**
 * Workspace page tests (Phase 1C): honest states without credentials.
 */
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "../test/utils";
import WorkspacePage from "./WorkspacePage";

describe("WorkspacePage", () => {
  it("states honestly that Supabase is not connected", () => {
    renderWithProviders(<WorkspacePage />);
    expect(screen.getByText("Supabase not connected")).toBeInTheDocument();
    expect(
      screen.getByText(/Documents, notes and search are not implemented yet/),
    ).toBeInTheDocument();
  });
});

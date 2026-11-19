/**
 * Settings page tests (Phase 1C): theme switching is real and persisted.
 */
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "../test/utils";
import SettingsPage from "./SettingsPage";

describe("SettingsPage", () => {
  it("switches and persists the theme", async () => {
    const user = userEvent.setup();
    renderWithProviders(<SettingsPage />);
    await user.click(screen.getByRole("radio", { name: "Dark" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(window.localStorage.getItem("mnemos.theme")).toBe("dark");
  });

  it("shows honest account state when unconfigured", () => {
    renderWithProviders(<SettingsPage />);
    expect(screen.getByText("Supabase not configured")).toBeInTheDocument();
  });
});

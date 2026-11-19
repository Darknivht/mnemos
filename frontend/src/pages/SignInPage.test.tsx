/**
 * Sign-in page tests (Phase 1B): honest unconfigured state; no fake login.
 */
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "../test/utils";
import SignInPage from "./SignInPage";

describe("SignInPage", () => {
  it("states honestly that Supabase is not configured", () => {
    renderWithProviders(<SignInPage />);
    expect(screen.getByRole("status")).toHaveTextContent(/not configured yet/i);
    expect(screen.queryByRole("button", { name: /sign in/i })).not.toBeInTheDocument();
  });
});

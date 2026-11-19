/**
 * UserMenu tests (Phase 1B): unconfigured and signed-out states are honest;
 * no fabricated identity.
 */
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { renderWithProviders } from "../../test/utils";
import { UserMenu } from "./UserMenu";

describe("UserMenu", () => {
  it("shows local mode when Supabase is unconfigured", () => {
    renderWithProviders(<UserMenu />);
    expect(screen.getByText("Local mode")).toBeInTheDocument();
  });
});

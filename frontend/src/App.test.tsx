/**
 * Status page foundation test: renders and reports backend state.
 * No product functionality is tested because none exists in Phase 0.
 */
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("App (Phase 0 status page)", () => {
  it("shows the phase banner and reports a reachable backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          status: "ok",
          app: "mnemos-backend",
          version: "0.0.0",
          environment: "test",
          integrations: { supabase: "not_configured", openrouter: "not_configured" },
        }),
      }),
    );

    render(<App />);
    expect(screen.getByText(/Phase 0 — engineering foundation/)).toBeDefined();
    await waitFor(() => {
      expect(screen.getByText(/reachable — v0\.0\.0/)).toBeDefined();
    });
  });

  it("reports an unreachable backend explicitly instead of failing silently", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("connection refused")));

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/unreachable \(connection refused\)/)).toBeDefined();
    });
  });
});

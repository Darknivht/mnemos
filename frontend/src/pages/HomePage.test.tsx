/**
 * Home page tests (Phase 1C): real integration check + honest empty states.
 */
import { screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { renderWithProviders } from "../test/utils";
import HomePage from "./HomePage";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "X-Request-ID": "test-rid" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("HomePage", () => {
  it("reports a reachable backend and versioned API", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/health")) {
          return jsonResponse({
            status: "ok",
            app: "mnemos-backend",
            version: "0.0.0",
            environment: "test",
            integrations: { supabase: "not_configured", openrouter: "not_configured" },
          });
        }
        return jsonResponse({ app: "mnemos-backend", api_version: "v1", version: "0.0.0" });
      }),
    );

    renderWithProviders(<HomePage />);
    await waitFor(() => {
      expect(screen.getByText(/reachable — v0\.0\.0/)).toBeInTheDocument();
    });
    expect(screen.getByText(/v1 contract confirmed/)).toBeInTheDocument();
    expect(screen.getByText("No conversations yet")).toBeInTheDocument();
  });

  it("shows an explicit error state with retry when the backend is down", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("connection refused")));

    renderWithProviders(<HomePage />);
    await waitFor(() => {
      expect(screen.getByRole("alert")).toBeInTheDocument();
    });
    expect(screen.getByText(/connection refused/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /try again/i })).toBeInTheDocument();
  });
});

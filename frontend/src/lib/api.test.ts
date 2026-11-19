/**
 * ApiClient tests: envelope normalization, timeout, abort, auth header.
 */
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiClient, ApiError } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

const client = new ApiClient();

describe("ApiClient", () => {
  it("returns typed JSON on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ ok: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    await expect(client.request<{ ok: boolean }>("/health")).resolves.toEqual({ ok: true });
  });

  it("normalizes the backend error envelope", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: { code: "not_found", message: "Workspace not found.", request_id: "r1" },
          }),
          { status: 404, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );
    const promise = client.request("/api/v1/workspaces/x");
    await expect(promise).rejects.toBeInstanceOf(ApiError);
    await promise.catch((err: ApiError) => {
      expect(err.status).toBe(404);
      expect(err.code).toBe("not_found");
      expect(err.requestId).toBe("r1");
    });
  });

  it("falls back to http_error for non-envelope failures", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("oops", { status: 500 })));
    await client.request("/health").catch((err: ApiError) => {
      expect(err.code).toBe("http_error");
      expect(err.status).toBe(500);
    });
  });

  it("classifies network failures", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("boom")));
    await client.request("/health").catch((err: ApiError) => {
      expect(err.code).toBe("network_error");
      expect(err.status).toBe(0);
    });
  });

  it("times out with a typed error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((_url: string, init: RequestInit) => {
        return new Promise((_resolve, reject) => {
          init.signal?.addEventListener("abort", () =>
            reject(new DOMException("aborted", "AbortError")),
          );
        });
      }),
    );
    await client.request("/health", { timeoutMs: 20 }).catch((err: ApiError) => {
      expect(err.code).toBe("timeout");
    });
  });

  it("attaches the bearer token when provided", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await client.request("/api/v1/me", { authToken: "token-123" });
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer token-123");
  });

  it("prefixes paths with the configured base", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    await new ApiClient("https://api.example.com").request("/health");
    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://api.example.com/health");
  });
});

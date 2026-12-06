/**
 * KnowledgeApi upload test (regression): the multipart upload must target the
 * configured API origin, not a bare relative path. A relative path hits the
 * static frontend host, where the SPA rewrite answers with index.html and a
 * 200, so the upload silently disappears.
 */
import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiClient } from "./api";
import { KnowledgeApi } from "./knowledgeApi";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("KnowledgeApi.upload", () => {
  it("posts multipart data to the configured API origin", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ id: "s1" }), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const api = new KnowledgeApi(new ApiClient("https://api.example.com"), "token-123");
    const file = new File(["hello"], "note.txt", { type: "text/plain" });
    await api.upload("ws-1", file);

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("https://api.example.com/api/v1/workspaces/ws-1/sources/upload");
    expect(init.method).toBe("POST");
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer token-123");
  });

  it("keeps same-origin behavior when no base is configured", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}", { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);

    const api = new KnowledgeApi(new ApiClient(), "token-123");
    await api.upload("ws-1", new File(["hello"], "note.txt", { type: "text/plain" }));

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/workspaces/ws-1/sources/upload");
  });
});

/**
 * Centralized backend API client (Phase 1A).
 *
 * - Configurable base path (VITE_API_BASE_PATH; dev proxy by default).
 * - Typed responses, consistent error normalization (backend error envelope),
 *   per-request timeout via AbortController, correlation id propagation.
 * - No hardcoded production URLs. Auth token attachment arrives in Phase 1B.
 */
import type { ErrorEnvelope } from "./contracts";

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly requestId: string;
  readonly details?: { field: string; problem: string }[];

  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string,
    details?: { field: string; problem: string }[],
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  timeoutMs?: number;
  signal?: AbortSignal;
  authToken?: string;
}

const DEFAULT_TIMEOUT_MS = 15_000;

/**
 * Session-expiry hook (gap G14): registered by AuthProvider so any API 401
 * on an authenticated call can surface a graceful re-sign-in state instead
 * of a raw error. Never fires for unauthenticated probes.
 */
let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

function isErrorEnvelope(value: unknown): value is ErrorEnvelope {
  if (typeof value !== "object" || value === null) return false;
  const error = (value as Record<string, unknown>).error;
  return (
    typeof error === "object" &&
    error !== null &&
    typeof (error as Record<string, unknown>).code === "string" &&
    typeof (error as Record<string, unknown>).message === "string"
  );
}

export class ApiClient {
  /**
   * @param basePath origin prefix for the backend. "" when the dev server
   * proxies same-origin; may be an absolute origin in other deployments.
   * Callers pass full paths: "/health", "/api/v1/meta", …
   */
  constructor(private readonly basePath: string = "") {}

  /** Absolute URL for a backend path (base origin prefix + path). */
  url(path: string): string {
    return `${this.basePath}${path}`;
  }

  async request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const { method = "GET", body, timeoutMs = DEFAULT_TIMEOUT_MS, signal, authToken } = options;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    const onOuterAbort = () => controller.abort();
    signal?.addEventListener("abort", onOuterAbort);

    const headers: Record<string, string> = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (authToken) headers["Authorization"] = `Bearer ${authToken}`;

    let response: Response;
    try {
      response = await fetch(this.url(path), {
        method,
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });
    } catch (err) {
      if (controller.signal.aborted && !signal?.aborted) {
        throw new ApiError(0, "timeout", `Request timed out after ${timeoutMs} ms.`, "-");
      }
      if (signal?.aborted) {
        throw new ApiError(0, "aborted", "Request was cancelled.", "-");
      }
      throw new ApiError(
        0,
        "network_error",
        err instanceof Error ? err.message : "Network request failed.",
        "-",
      );
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener("abort", onOuterAbort);
    }

    const requestId = response.headers.get("X-Request-ID") ?? "-";
    let payload: unknown = null;
    const text = await response.text();
    if (text) {
      try {
        payload = JSON.parse(text);
      } catch {
        payload = null;
      }
    }

    if (!response.ok) {
      if (response.status === 401 && authToken && unauthorizedHandler) {
        unauthorizedHandler();
      }
      if (isErrorEnvelope(payload)) {
        const e = payload.error;
        throw new ApiError(
          response.status,
          e.code,
          e.message,
          e.request_id || requestId,
          e.details,
        );
      }
      throw new ApiError(
        response.status,
        "http_error",
        `Request failed with HTTP ${response.status}.`,
        requestId,
      );
    }

    return payload as T;
  }
}

# ADR-007 — API versioning and common contract conventions

- **Date:** 2026-11-19
- **Status:** Accepted (Phase 1A)

## Context

Phase 0 deferred the API versioning decision until the first product endpoint
(DECISIONS.md). Phase 1A establishes the real API surface, error handling and
frontend client, so the conventions must now be fixed.

## Decision

1. **Path versioning**: product endpoints live under `/api/v1`. Breaking changes
   introduce `/api/v2` with a documented deprecation window for v1. Additive
   changes (new optional fields, new endpoints) stay in v1.
2. **`/health` is unversioned**: an operational probe, not a product contract.
3. **Common error envelope** for every non-2xx response:
   `{"error": {"code", "message", "request_id", "details"?}}`.
   `code` is stable/machine-readable; `message` is display-safe; `details`
   carries field-level validation problems only. Unexpected errors return a
   generic message; tracebacks are logged server-side only.
4. **Correlation ids**: every request gets `X-Request-ID` (safe incoming values
   accepted, otherwise generated); echoed on responses, error envelopes and
   every log line.
5. **Contracts**: backend Pydantic models in `mnemos/contracts/` are the single
   source of truth; `frontend/src/lib/contracts.ts` mirrors them; OpenAPI is
   generated at `/openapi.json` (docs at `/docs`, development only).
6. **Frontend client**: one `ApiClient` (configurable base, typed responses,
   envelope normalization, timeout via AbortController, bearer-token support).
   Dev server proxies `/api` and `/health` same-origin; no hardcoded origins.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Header/media-type versioning | Harder to test/debug and to proxy; path versioning is the boring, visible choice |
| No versioning until needed | Retrofitting versions onto live clients is a breaking change by itself |
| GraphQL | No requirement; adds schema/tooling surface for a small REST surface |
| Per-endpoint ad-hoc error shapes | Violates consistent client error handling (RULES §4/§10) |

## Consequences

- Clients can rely on one error shape and one correlation mechanism from day one.
- Contract drift between Pydantic and TS mirrors is caught by tests on both sides.
- Cost: one extra path segment; negligible.

**Replaceability:** conventions are framework-agnostic JSON; portable.

## Verification

Phase 1A tests: envelope for 404/409/422/500, request-id propagation and
sanitization, OpenAPI availability/dev-only docs, client envelope/timeout/auth
tests; live browser check of `/health` + `/api/v1/meta` through the dev proxy.

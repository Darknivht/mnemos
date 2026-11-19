# ADR-003 — Backend: Python 3.12 + FastAPI + Pydantic v2, managed by uv

- **Date:** 2026-11-19
- **Status:** Accepted

## Context

TD-01 requires a single-process API server with mature JSON-schema tooling and good text-
extraction library support. The directive specifies a Python backend. The dev machine has
Python 3.15.2 (very new; wheel coverage risk), plus 3.14/3.13/3.12 available; `uv` 0.9.5 is
installed.

## Decision

- **Python 3.12** pinned via `backend/.python-version` and `requires-python >=3.12,<3.13`.
  3.12 is mature with complete wheel coverage for the future ingestion/embedding stack
  (pypdf/python-docx/sentence-transformers class libraries).
- **FastAPI 0.165** + **uvicorn 0.54**: typed routes, generated OpenAPI, Pydantic-native.
- **Pydantic 2.14** + **pydantic-settings 2.16**: boundary validation and fail-fast env config.
- **httpx 0.28**: async HTTP client for the future OpenRouter adapter and TestClient.
- **uv** for environment + lockfile (`uv.lock` committed); **ruff** (lint+format, incl.
  security rules) and **mypy 2.4 strict**; **pytest 9**.
- Deferred (added when their phase needs them, with justification): supabase-py, PDF/DOCX
  extraction, embedding library. Not installed now — Phase 0 installs only what it uses.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Django/DRF | Heavier; ORM-centric pattern conflicts with Supabase-managed schema + repositories; admin/auth machinery duplicates Supabase Auth |
| Flask | Manual validation/OpenAPI assembly; FastAPI gives both natively |
| Python 3.15 (system default) | Too new: incomplete binary-wheel ecosystem for the Phase 1–2 ML/parsing stack; reproducibility risk |
| poetry/pip-tools | uv is installed, faster, and provides lockfiles + interpreter management in one tool |
| Node backend | Directive specifies Python; text-extraction/embedding ecosystem favours Python |

## Consequences

- Reproducible environment from `uv.lock` on any machine (NFR-011); CI uses the same pin.
- Strict mypy + ruff security rules enforce RULES.md mechanically.
- Single process serves API (and later the built frontend) — NFR-008 preserved.
- Risk: FastAPI/Starlette move quickly; minor-version pinning (`<0.166`) contains drift.
  A deprecation warning exists in starlette's TestClient (httpx→httpx2 transition); tracked,
  harmless, revisit on next dependency bump.

**Replaceability:** framework is replaceable behind the service layer; business logic will
live in services, not routes.

## Verification

Phase 0 checks executed: ruff check/format, mypy strict, pytest (25 tests) — all pass on
CPython 3.12.7.

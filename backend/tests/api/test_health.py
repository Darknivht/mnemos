"""API foundation tests: application startup and /health.

Traceability: NFR-006 (explicit status), NFR-004 (no secrets in payloads),
NFR-012 (runnable application). No product endpoints exist in Phase 0.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from mnemos.config import Settings
from mnemos.main import create_app


def make_client(**overrides: object) -> TestClient:
    base: dict[str, object] = {"_env_file": None, "app_env": "test"}
    base.update(overrides)
    settings = Settings(**base)  # type: ignore[arg-type]
    return TestClient(create_app(settings))


class TestHealth:
    def test_health_ok_without_credentials(self) -> None:
        with make_client() as client:
            response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["app"] == "mnemos-backend"
        assert body["environment"] == "test"
        assert body["integrations"] == {
            "supabase": "not_configured",
            "openrouter": "not_configured",
        }

    def test_health_reports_configured_integrations(self) -> None:
        with make_client(
            supabase_url="https://abcdefgh.supabase.co",
            supabase_anon_key="eyJhbGciOiJIUzI1NiJ9.test.signature",
            openrouter_api_key="sk-or-v1-testvalue",
        ) as client:
            body = client.get("/health").json()
        assert body["integrations"] == {"supabase": "configured", "openrouter": "configured"}

    def test_health_never_leaks_secret_values(self) -> None:
        secret = "sk-or-v1-do-not-leak"
        with make_client(openrouter_api_key=secret, supabase_service_key=secret) as client:
            response = client.get("/health")
        assert secret not in response.text

    def test_no_knowledge_engine_routes_exist(self) -> None:
        """Phase 1 boundary: no ingestion/retrieval/agent/chat endpoints yet."""
        with make_client() as client:
            app_routes = {getattr(r, "path", "") for r in client.app.routes}  # type: ignore[attr-defined]
        forbidden_prefixes = ("/chat", "/agents", "/documents", "/knowledge", "/retrieval")
        assert not any(
            p.startswith(forbidden_prefixes) or "/chat" in p or "/documents" in p
            for p in app_routes
        )


class TestCors:
    def test_configured_origin_allowed(self) -> None:
        with make_client() as client:
            response = client.get("/health", headers={"Origin": "http://localhost:5173"})
        assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"

    def test_unknown_origin_not_allowed(self) -> None:
        with make_client() as client:
            response = client.get("/health", headers={"Origin": "https://evil.example"})
        assert response.headers.get("access-control-allow-origin") != "https://evil.example"

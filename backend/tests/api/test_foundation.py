"""API foundation tests: error envelope, correlation ids, versioned meta.

Traceability: NFR-006 (explicit failure), RULES §4/§10 (typed errors, safe
messages), ADR-007 (versioning), NFR-004 (no internals leaked).
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from mnemos.config import Settings
from mnemos.errors import Conflict, NotFound
from mnemos.main import create_app


class EchoBody(BaseModel):
    name: str = Field(min_length=1, max_length=10)


def make_client(**overrides: object) -> TestClient:
    base: dict[str, object] = {"_env_file": None, "app_env": "test"}
    base.update(overrides)
    settings = Settings(**base)  # type: ignore[arg-type]
    return TestClient(create_app(settings), raise_server_exceptions=False)


class TestMeta:
    def test_meta_reports_versioned_api(self) -> None:
        with make_client() as client:
            body = client.get("/api/v1/meta").json()
        assert body == {"app": "mnemos-backend", "api_version": "v1", "version": "0.0.0"}


class TestRequestId:
    def test_generated_request_id_on_response(self) -> None:
        with make_client() as client:
            response = client.get("/health")
        rid = response.headers.get("x-request-id")
        assert rid and len(rid) == 32

    def test_safe_incoming_request_id_preserved(self) -> None:
        with make_client() as client:
            response = client.get("/health", headers={"X-Request-ID": "trace-abc_123"})
        assert response.headers["x-request-id"] == "trace-abc_123"

    def test_unsafe_incoming_request_id_replaced(self) -> None:
        with make_client() as client:
            response = client.get("/health", headers={"X-Request-ID": "bad id\r\ninjection"})
        assert response.headers["x-request-id"] != "bad id\r\ninjection"


class TestErrorEnvelope:
    def test_unknown_route_uses_envelope(self) -> None:
        with make_client() as client:
            response = client.get("/api/v1/does-not-exist")
        assert response.status_code == 404
        body = response.json()
        assert body["error"]["code"] == "not_found"
        assert body["error"]["request_id"] == response.headers["x-request-id"]

    def test_domain_errors_map_to_status_and_code(self) -> None:
        app = create_app(Settings(_env_file=None, app_env="test"))

        @app.get("/api/v1/_test/notfound")
        def _nf() -> None:
            raise NotFound("Workspace not found.")

        @app.get("/api/v1/_test/conflict")
        def _cf() -> None:
            raise Conflict("Name already exists.")

        with TestClient(app) as client:
            r1 = client.get("/api/v1/_test/notfound")
            r2 = client.get("/api/v1/_test/conflict")
        assert (r1.status_code, r1.json()["error"]["code"]) == (404, "not_found")
        assert (r2.status_code, r2.json()["error"]["code"]) == (409, "conflict")

    def test_schema_validation_returns_field_details(self) -> None:
        app = create_app(Settings(_env_file=None, app_env="test"))

        @app.post("/api/v1/_test/echo")
        def _echo(body: EchoBody) -> EchoBody:
            return body

        with TestClient(app) as client:
            response = client.post("/api/v1/_test/echo", json={"name": ""})
        assert response.status_code == 422
        error = response.json()["error"]
        assert error["code"] == "validation_error"
        assert error["details"] and error["details"][0]["field"].endswith("name")

    def test_unexpected_error_is_sanitized(self) -> None:
        app = create_app(Settings(_env_file=None, app_env="test"))

        @app.get("/api/v1/_test/boom")
        def _boom() -> None:
            raise RuntimeError("secret-internal-detail")

        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/v1/_test/boom")
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "internal_error"
        assert "secret-internal-detail" not in response.text


class TestOpenApi:
    def test_docs_available_in_development(self) -> None:
        with make_client(app_env="development") as client:
            assert client.get("/docs").status_code == 200
            schema = client.get("/openapi.json").json()
        assert "/api/v1/meta" in schema["paths"]
        assert "/health" in schema["paths"]

    def test_docs_disabled_in_production(self) -> None:
        with make_client(app_env="production") as client:
            assert client.get("/docs").status_code == 404

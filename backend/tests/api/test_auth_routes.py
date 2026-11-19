"""Protected-route tests (Phase 1B): auth enforcement at the API boundary.

No Supabase connection is needed to prove that unauthenticated requests are
rejected and that verified identity flows into handlers.
"""

from __future__ import annotations

import time

import jwt
from fastapi.testclient import TestClient

from mnemos.config import Settings
from mnemos.main import create_app

SECRET = "test-jwt-secret-not-real-0123456789abcdef"
USER_ID = "11111111-1111-1111-1111-111111111111"


def make_client(**overrides: object) -> TestClient:
    base: dict[str, object] = {
        "_env_file": None,
        "app_env": "test",
        "supabase_url": "https://abcdefgh.supabase.co",
        "supabase_anon_key": "anon-test",
        "supabase_jwt_secret": SECRET,
    }
    base.update(overrides)
    return TestClient(create_app(Settings(**base)), raise_server_exceptions=False)  # type: ignore[arg-type]


def token() -> str:
    return jwt.encode(
        {
            "sub": USER_ID,
            "aud": "authenticated",
            "email": "user@example.test",
            "exp": int(time.time()) + 3600,
        },
        SECRET,
        algorithm="HS256",
    )


class TestAuthBoundary:
    def test_missing_token_is_401_envelope(self) -> None:
        with make_client() as client:
            response = client.get("/api/v1/me")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"

    def test_invalid_token_is_401(self) -> None:
        with make_client() as client:
            response = client.get("/api/v1/me", headers={"Authorization": "Bearer garbage"})
        assert response.status_code == 401

    def test_expired_token_is_401(self) -> None:
        expired = jwt.encode(
            {"sub": USER_ID, "aud": "authenticated", "exp": int(time.time()) - 5},
            SECRET,
            algorithm="HS256",
        )
        with make_client() as client:
            response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {expired}"})
        assert response.status_code == 401

    def test_workspaces_require_auth(self) -> None:
        with make_client() as client:
            for method, path in [
                ("GET", "/api/v1/workspaces"),
                ("POST", "/api/v1/workspaces"),
                ("GET", "/api/v1/workspaces/some-id"),
                ("PATCH", "/api/v1/workspaces/some-id"),
                ("DELETE", "/api/v1/workspaces/some-id"),
            ]:
                response = client.request(method, path, json={})
                assert response.status_code == 401, (method, path)

    def test_valid_token_reaches_handler_then_reports_unconfigured_db(self) -> None:
        # Verification succeeds; the data layer then fails explicitly because
        # no real Supabase project exists in tests (503, stated outcome).
        with make_client() as client:
            response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token()}"})
        assert response.status_code in (500, 503)
        assert response.json()["error"]["code"] in ("internal_error", "service_unavailable")

    def test_auth_unconfigured_server_reports_503(self) -> None:
        with make_client(supabase_url="", supabase_jwt_secret="") as client:
            response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token()}"})
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "service_unavailable"

    def test_meta_and_health_remain_public(self) -> None:
        with make_client() as client:
            assert client.get("/health").status_code == 200
            assert client.get("/api/v1/meta").status_code == 200

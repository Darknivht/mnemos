"""Token verification tests (Phase 1B, ADR-009).

Real HS256 tokens signed with a test secret; expired/wrong-audience/
wrong-signature/garbage tokens must all fail with typed Unauthorized.
No network, no real credentials.
"""

from __future__ import annotations

import time

import jwt
import pytest

from mnemos.config import Settings
from mnemos.errors import ServiceUnavailable, Unauthorized
from mnemos.integrations.supabase.auth import TokenVerifier

SECRET = "test-jwt-secret-not-real-0123456789abcdef"
USER_ID = "11111111-1111-1111-1111-111111111111"


def make_verifier(**overrides: object) -> TokenVerifier:
    base: dict[str, object] = {
        "_env_file": None,
        "supabase_url": "https://abcdefgh.supabase.co",
        "supabase_anon_key": "anon-test",
        "supabase_jwt_secret": SECRET,
    }
    base.update(overrides)
    return TokenVerifier(Settings(**base))  # type: ignore[arg-type]


def make_token(**claims: object) -> str:
    payload: dict[str, object] = {
        "sub": USER_ID,
        "aud": "authenticated",
        "email": "user@example.test",
        "exp": int(time.time()) + 3600,
        "iat": int(time.time()),
    }
    payload.update(claims)
    return jwt.encode(payload, SECRET, algorithm="HS256")


class TestVerify:
    def test_valid_token_yields_identity(self) -> None:
        context = make_verifier().verify(make_token())
        assert context.user_id == USER_ID
        assert context.email == "user@example.test"

    def test_expired_token_rejected(self) -> None:
        with pytest.raises(Unauthorized, match="expired"):
            make_verifier().verify(make_token(exp=int(time.time()) - 10))

    def test_wrong_audience_rejected(self) -> None:
        with pytest.raises(Unauthorized):
            make_verifier().verify(make_token(aud="anon"))

    def test_wrong_signature_rejected(self) -> None:
        token = jwt.encode(
            {"sub": USER_ID, "aud": "authenticated", "exp": int(time.time()) + 3600},
            "different-secret-0123456789abcdef",
            algorithm="HS256",
        )
        with pytest.raises(Unauthorized):
            make_verifier().verify(token)

    def test_garbage_token_rejected(self) -> None:
        with pytest.raises(Unauthorized):
            make_verifier().verify("not-a-jwt")

    def test_missing_subject_rejected(self) -> None:
        token = jwt.encode(
            {"aud": "authenticated", "exp": int(time.time()) + 3600},
            SECRET,
            algorithm="HS256",
        )
        with pytest.raises(Unauthorized):
            make_verifier().verify(token)

    def test_unconfigured_verifier_reports_unavailable(self) -> None:
        verifier = make_verifier(supabase_url="", supabase_jwt_secret="")
        assert verifier.configured is False
        with pytest.raises(ServiceUnavailable):
            verifier.verify(make_token())

    def test_hs256_without_secret_rejected(self) -> None:
        verifier = make_verifier(supabase_jwt_secret="")
        with pytest.raises(Unauthorized):
            verifier.verify(make_token())

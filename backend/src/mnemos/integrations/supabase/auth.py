"""Server-side Supabase JWT verification (FR-003, NFR-005, ADR-009).

Never trust a frontend-supplied user id: identity comes ONLY from a verified
Supabase access token. Verification supports both signing schemes Supabase
uses, selected by the token's `alg` header:

- HS256 (legacy projects): verified with the project JWT secret
  (`SUPABASE_JWT_SECRET`, server-side env).
- ES256/RS256 (current signing keys): verified via the project's public JWKS
  endpoint (`<project>/auth/v1/.well-known/jwks.json`), cached by PyJWT.

Claims checked: signature, expiry, audience ("authenticated"). The subject
(`sub`) is the auth user id. Failures raise typed Unauthorized errors; no
token material is ever logged.
"""

from __future__ import annotations

from dataclasses import dataclass

import jwt
from jwt import PyJWKClient

from mnemos.config import Settings
from mnemos.errors import ServiceUnavailable, Unauthorized

_ALLOWED_ASYMMETRIC = ("ES256", "RS256")
_AUDIENCE = "authenticated"


@dataclass(frozen=True)
class AuthContext:
    """Verified identity for the current request."""

    user_id: str
    email: str | None
    access_token: str


class TokenVerifier:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._jwks: PyJWKClient | None = None
        if settings.supabase_url:
            self._jwks = PyJWKClient(
                f"{settings.supabase_url}/auth/v1/.well-known/jwks.json",
                cache_keys=True,
                lifespan=3600,
            )

    @property
    def configured(self) -> bool:
        return bool(self._settings.supabase_url) and (
            bool(self._settings.supabase_jwt_secret.get_secret_value()) or self._jwks is not None
        )

    def verify(self, token: str) -> AuthContext:
        if not self.configured:
            raise ServiceUnavailable("Authentication is not configured on this server.")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.InvalidTokenError as exc:
            raise Unauthorized("Invalid authentication token.") from exc

        alg = header.get("alg", "")
        try:
            if alg == "HS256":
                secret = self._settings.supabase_jwt_secret.get_secret_value()
                if not secret:
                    raise Unauthorized("Invalid authentication token.")
                claims = jwt.decode(token, secret, algorithms=["HS256"], audience=_AUDIENCE)
            elif alg in _ALLOWED_ASYMMETRIC and self._jwks is not None:
                key = self._jwks.get_signing_key_from_jwt(token).key
                claims = jwt.decode(token, key, algorithms=[alg], audience=_AUDIENCE)
            else:
                raise Unauthorized("Invalid authentication token.")
        except jwt.ExpiredSignatureError as exc:
            raise Unauthorized("Authentication token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise Unauthorized("Invalid authentication token.") from exc

        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise Unauthorized("Invalid authentication token.")
        email = claims.get("email")
        return AuthContext(
            user_id=subject,
            email=email if isinstance(email, str) else None,
            access_token=token,
        )

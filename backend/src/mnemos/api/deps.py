"""Authentication dependencies for protected routes (Phase 1B).

`require_auth` extracts the Bearer token, verifies it server-side and returns
an AuthContext. A missing/invalid token is a typed 401 — never a silent
fallback to an anonymous identity.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from mnemos.config import Settings
from mnemos.errors import Unauthorized
from mnemos.integrations.supabase.auth import AuthContext, TokenVerifier

_bearer = HTTPBearer(auto_error=False)


def get_settings_dep(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_verifier(request: Request) -> TokenVerifier:
    verifier: TokenVerifier = request.app.state.token_verifier
    return verifier


def require_auth(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    verifier: Annotated[TokenVerifier, Depends(get_verifier)],
) -> AuthContext:
    if credentials is None or not credentials.credentials:
        raise Unauthorized("Authentication required.")
    return verifier.verify(credentials.credentials)


AuthDep = Annotated[AuthContext, Depends(require_auth)]
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]

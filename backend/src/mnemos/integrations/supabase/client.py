"""Supabase client construction (ADR-009).

Two client modes, both server-side:

- **User-scoped** (default): anon key + the requester's verified access token
  injected as Authorization. Every query is RLS-enforced as that user. This is
  the path repositories use for user requests.
- **Privileged** (exceptional): service-role key, bypasses RLS. Constructed
  only by reviewed server procedures, never for ordinary user requests.

Clients are created per request (cheap wrappers over HTTP); no global mutable
client state. The service key never leaves this module's process.
"""

from __future__ import annotations

from supabase import Client, create_client

from mnemos.config import Settings
from mnemos.errors import ServiceUnavailable


def _require_url(settings: Settings) -> str:
    if not settings.supabase_url:
        raise ServiceUnavailable("Supabase is not configured on this server.")
    return settings.supabase_url


def user_client(settings: Settings, access_token: str) -> Client:
    """RLS-enforced client acting as the authenticated user."""
    url = _require_url(settings)
    anon = settings.supabase_anon_key.get_secret_value()
    if not anon:
        raise ServiceUnavailable("Supabase is not configured on this server.")
    client = create_client(url, anon)
    client.postgrest.auth(access_token)
    return client


def privileged_client(settings: Settings) -> Client:
    """Service-role client. REVIEWED SERVER PROCEDURES ONLY."""
    url = _require_url(settings)
    service = settings.supabase_service_key.get_secret_value()
    if not service:
        raise ServiceUnavailable("Privileged Supabase access is not configured.")
    return create_client(url, service)

"""Integration fixtures: real Supabase access, explicitly opt-in.

These tests run ONLY when a Supabase stack is reachable and configured:
  - local CLI stack (`supabase start`, requires Docker), or
  - a remote test project (never production).

Enable by setting MNEMOS_TEST_SUPABASE=1 plus SUPABASE_URL / SUPABASE_ANON_KEY
(and SUPABASE_SERVICE_KEY for user provisioning) in the environment or .env.
Without them every test here SKIPS with a stated reason — never silently
passes (directive: report untestable items honestly).
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator

import pytest
from supabase import Client, create_client

from tests.integration.support import IntegrationUser

pytestmark = pytest.mark.integration


def _enabled() -> bool:
    return os.environ.get("MNEMOS_TEST_SUPABASE") == "1"


def _env(name: str) -> str:
    return os.environ.get(name, "").strip()


@pytest.fixture(scope="session")
def supabase_url() -> str:
    if not _enabled():
        pytest.skip("MNEMOS_TEST_SUPABASE != 1: Supabase integration tests disabled")
    url = _env("SUPABASE_URL")
    if not url or "your-" in url:
        pytest.skip("SUPABASE_URL not configured for integration tests")
    return url.rstrip("/")


@pytest.fixture(scope="session")
def admin_client(supabase_url: str) -> Client:
    service = _env("SUPABASE_SERVICE_KEY")
    if not service or "your-" in service:
        pytest.skip("SUPABASE_SERVICE_KEY required to provision test users")
    return create_client(supabase_url, service)


@pytest.fixture(scope="session")
def anon_key() -> str:
    key = _env("SUPABASE_ANON_KEY")
    if not key or "your-" in key:
        pytest.skip("SUPABASE_ANON_KEY not configured for integration tests")
    return key


def _make_user(admin: Client, url: str, anon: str) -> Iterator[IntegrationUser]:
    email = f"mnemos-test-{uuid.uuid4().hex[:12]}@example.test"
    password = f"Test-{uuid.uuid4().hex}"
    created = admin.auth.admin.create_user(
        {"email": email, "password": password, "email_confirm": True}
    )
    user_id = created.user.id
    client = create_client(url, anon)
    session = client.auth.sign_in_with_password({"email": email, "password": password})
    assert session.session is not None
    client.postgrest.auth(session.session.access_token)
    try:
        yield IntegrationUser(
            id=user_id,
            email=email,
            password=password,
            access_token=session.session.access_token,
            client=client,
        )
    finally:
        admin.auth.admin.delete_user(user_id)


@pytest.fixture(scope="session")
def user_a(admin_client: Client, supabase_url: str, anon_key: str) -> Iterator[IntegrationUser]:
    yield from _make_user(admin_client, supabase_url, anon_key)


@pytest.fixture(scope="session")
def user_b(admin_client: Client, supabase_url: str, anon_key: str) -> Iterator[IntegrationUser]:
    yield from _make_user(admin_client, supabase_url, anon_key)

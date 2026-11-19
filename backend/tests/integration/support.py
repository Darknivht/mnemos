"""Shared types for Supabase integration tests."""

from __future__ import annotations

from dataclasses import dataclass

from supabase import Client


@dataclass
class IntegrationUser:
    id: str
    email: str
    password: str
    access_token: str
    client: Client

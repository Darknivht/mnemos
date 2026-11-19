"""Workspace contracts (Phase 1B). Mirrored in frontend/src/lib/contracts.ts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


class WorkspaceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)


class Workspace(BaseModel):
    id: str
    owner_id: str
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class WorkspaceList(BaseModel):
    workspaces: list[Workspace]


class Profile(BaseModel):
    id: str
    display_name: str
    created_at: datetime
    updated_at: datetime


class MeResponse(BaseModel):
    """Verified identity + profile. The user id comes from the JWT, never input."""

    user_id: str
    email: str | None
    profile: Profile | None

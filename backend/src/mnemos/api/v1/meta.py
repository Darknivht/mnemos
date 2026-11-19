"""Meta endpoints: non-secret API identity for integration checks."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from mnemos import __version__

router = APIRouter(tags=["meta"])


class MetaResponse(BaseModel):
    app: Literal["mnemos-backend"]
    api_version: Literal["v1"]
    version: str


@router.get("/meta", response_model=MetaResponse)
def meta() -> MetaResponse:
    """Confirm the versioned API is reachable. No infrastructure details."""
    return MetaResponse(app="mnemos-backend", api_version="v1", version=__version__)

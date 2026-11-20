"""Knowledge routes (Phase 2B): sources, uploads, notes. Thin handlers."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile, status

from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.api.rate_limit import enforce_rate_limit
from mnemos.contracts.knowledge import NoteCreate, SourceDetail, SourceList, SourceRecord
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.errors import ValidationFailure
from mnemos.integrations.supabase.client import user_client
from mnemos.services.ingestion_service import MAX_FILE_BYTES, IngestionService

router = APIRouter(prefix="/workspaces/{workspace_id}/sources", tags=["knowledge"])


def _service(request: Request, auth: AuthDep, settings: SettingsDep) -> IngestionService:
    client = user_client(settings, auth.access_token)
    return IngestionService(
        client, KnowledgeRepository(client), SupabaseWorkspaceRepository(client)
    )


@router.get("", response_model=SourceList)
def list_sources(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> SourceList:
    service = _service(request, auth, settings)
    return SourceList(sources=service.list_sources(auth.user_id, workspace_id))


@router.post(
    "/upload",
    response_model=SourceRecord,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_rate_limit)],
)
async def upload_document(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    file: Annotated[UploadFile, File()],
    media_type: Annotated[str | None, Form()] = None,
) -> SourceRecord:
    data = await file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValidationFailure("The file exceeds the 20 MiB limit.")
    service = _service(request, auth, settings)
    outcome = service.ingest_document(
        auth.user_id, workspace_id, data, file.filename or "upload", media_type
    )
    return outcome.source


@router.post("/notes", response_model=SourceRecord, status_code=status.HTTP_201_CREATED)
def create_note(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    data: NoteCreate,
) -> SourceRecord:
    service = _service(request, auth, settings)
    outcome = service.create_note(auth.user_id, workspace_id, data.title, data.content)
    return outcome.source


detail_router = APIRouter(prefix="/sources", tags=["knowledge"])


@detail_router.get("/{source_id}", response_model=SourceDetail)
def get_source(
    request: Request, auth: AuthDep, settings: SettingsDep, source_id: str
) -> SourceDetail:
    return _service(request, auth, settings).get_detail(auth.user_id, source_id)


@detail_router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(
    request: Request, auth: AuthDep, settings: SettingsDep, source_id: str
) -> Response:
    _service(request, auth, settings).delete_source(auth.user_id, source_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

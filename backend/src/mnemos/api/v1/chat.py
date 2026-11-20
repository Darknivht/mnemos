"""Chat API (Phase 3B/4B): orchestrated and direct-specialist questions.

The orchestrator owns control flow; this route only validates and delegates.
`baseline=true` runs the conventional RAG path for evaluation (same corpus,
model and retrieval; no verification) — clearly recorded as baseline.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from mnemos.agents.orchestrator import Orchestrator
from mnemos.api.deps import AuthDep, SettingsDep
from mnemos.api.rate_limit import enforce_rate_limit
from mnemos.contracts.generation import GroundedAnswer
from mnemos.errors import ValidationFailure
from mnemos.integrations.openrouter import OpenRouterAdapter
from mnemos.integrations.supabase.client import user_client
from mnemos.services.conversation_service import (
    ConversationCreate,
    ConversationDetail,
    ConversationList,
    ConversationService,
)

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["chat"])


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None
    mode: Literal["orchestrated", "direct"] = "orchestrated"
    agent_id: Literal["retrieval", "memory", "verification"] | None = None
    baseline: bool = False


class AskResponse(BaseModel):
    answer: GroundedAnswer
    interaction_id: str
    evidence_count: int


@router.post("/ask", response_model=AskResponse, dependencies=[Depends(enforce_rate_limit)])
def ask(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    body: AskRequest,
) -> AskResponse:
    if body.mode == "direct" and body.agent_id is None:
        raise ValidationFailure("Direct mode requires agent_id (a specialist).")
    if body.mode == "orchestrated" and body.agent_id is not None:
        raise ValidationFailure("Orchestrated mode must not name a specialist.")
    client = user_client(settings, auth.access_token)
    orchestrator = Orchestrator(client, OpenRouterAdapter(settings))
    result = orchestrator.ask(
        auth.user_id,
        workspace_id,
        body.question,
        conversation_id=body.conversation_id,
        mode=body.mode,
        agent_id=body.agent_id,
        baseline=body.baseline,
    )
    return AskResponse(
        answer=result.answer,
        interaction_id=result.interaction_id,
        evidence_count=len(result.retrieval.results),
    )


conversations_router = APIRouter(
    prefix="/workspaces/{workspace_id}/conversations", tags=["conversations"]
)


@conversations_router.get("", response_model=ConversationList)
def list_conversations(
    request: Request, auth: AuthDep, settings: SettingsDep, workspace_id: str
) -> ConversationList:
    client = user_client(settings, auth.access_token)
    return ConversationService(client).list_for_workspace(auth.user_id, workspace_id)


@conversations_router.post("", response_model=ConversationDetail, status_code=201)
def create_conversation(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    body: ConversationCreate,
) -> ConversationDetail:
    if body.workspace_id != workspace_id:
        raise ValidationFailure("workspace_id in body must match the path.")
    client = user_client(settings, auth.access_token)
    service = ConversationService(client)
    conversation = service.create(auth.user_id, body)
    return service.get(auth.user_id, conversation.id)


@conversations_router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    conversation_id: str,
) -> ConversationDetail:
    client = user_client(settings, auth.access_token)
    detail = ConversationService(client).get(auth.user_id, conversation_id)
    if detail.conversation.workspace_id != workspace_id:
        from mnemos.errors import NotFound

        raise NotFound("Conversation not found.")
    return detail


@conversations_router.delete("/{conversation_id}", status_code=204)
def delete_conversation(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    workspace_id: str,
    conversation_id: str,
) -> None:
    client = user_client(settings, auth.access_token)
    service = ConversationService(client)
    detail = service.get(auth.user_id, conversation_id)
    if detail.conversation.workspace_id != workspace_id:
        from mnemos.errors import NotFound

        raise NotFound("Conversation not found.")
    service.delete(auth.user_id, conversation_id)

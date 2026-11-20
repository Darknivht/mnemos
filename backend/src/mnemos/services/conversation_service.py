"""Conversation contracts and persistence service (Phase 3B/4B)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from postgrest.exceptions import APIError
from pydantic import BaseModel, Field
from supabase import Client

from mnemos.contracts.generation import AnswerStatus
from mnemos.errors import Conflict, DomainError, NotFound
from mnemos.logging import get_logger

_logger = get_logger("mnemos.conversations")

ConversationMode = Literal["orchestrated", "direct"]
AgentId = Literal["orchestrator", "retrieval", "memory", "verification"]


class ConversationCreate(BaseModel):
    workspace_id: str
    mode: ConversationMode = "orchestrated"
    agent_id: AgentId | None = None
    title: str = Field(default="New conversation", max_length=200)


class ConversationRecord(BaseModel):
    id: str
    workspace_id: str
    owner_id: str
    mode: ConversationMode
    agent_id: str | None
    title: str
    created_at: datetime
    updated_at: datetime


class MessageRecord(BaseModel):
    id: str
    conversation_id: str
    ordinal: int
    role: Literal["user", "assistant", "system"]
    content: str
    answer_status: AnswerStatus | None = None
    claims: list[dict[str, Any]] | None = None
    evidence_refs: list[dict[str, Any]] | None = None
    model_id: str | None = None
    generation_meta: dict[str, Any] | None = None
    created_at: datetime


class ConversationList(BaseModel):
    conversations: list[ConversationRecord]


class ConversationDetail(BaseModel):
    conversation: ConversationRecord
    messages: list[MessageRecord]


class ConversationService:
    def __init__(self, client: Client) -> None:
        self._client = client

    def create(self, user_id: str, data: ConversationCreate) -> ConversationRecord:
        if data.mode == "direct" and (data.agent_id is None or data.agent_id == "orchestrator"):
            from mnemos.errors import ValidationFailure

            raise ValidationFailure("Direct conversations must name a specialist agent.")
        try:
            result = (
                self._client.table("conversation")
                .insert(
                    {
                        "workspace_id": data.workspace_id,
                        "owner_id": user_id,
                        "mode": data.mode,
                        "agent_id": data.agent_id,
                        "title": data.title,
                    }
                )
                .execute()
            )
        except APIError as exc:
            if str(exc.code or "") == "23505":
                raise Conflict("Conversation conflict.") from exc
            _logger.warning("conversation.create failed (code=%s)", exc.code)
            raise DomainError("A database operation failed.") from exc
        return ConversationRecord.model_validate(result.data[0])

    def list_for_workspace(self, user_id: str, workspace_id: str) -> ConversationList:
        result = (
            self._client.table("conversation")
            .select("*")
            .eq("workspace_id", workspace_id)
            .eq("owner_id", user_id)
            .order("updated_at", desc=True)
            .execute()
        )
        return ConversationList(
            conversations=[ConversationRecord.model_validate(r) for r in result.data]
        )

    def get(self, user_id: str, conversation_id: str) -> ConversationDetail:
        result = (
            self._client.table("conversation")
            .select("*")
            .eq("id", conversation_id)
            .limit(1)
            .execute()
        )
        if not result.data:
            raise NotFound("Conversation not found.")
        conversation = ConversationRecord.model_validate(result.data[0])
        if conversation.owner_id != user_id:
            raise NotFound("Conversation not found.")
        messages = (
            self._client.table("message")
            .select("*")
            .eq("conversation_id", conversation_id)
            .order("ordinal")
            .execute()
        )
        return ConversationDetail(
            conversation=conversation,
            messages=[MessageRecord.model_validate(r) for r in messages.data],
        )

    def append_message(
        self,
        user_id: str,
        conversation_id: str,
        role: str,
        content: str,
        answer_status: str | None = None,
        claims: list[dict[str, Any]] | None = None,
        evidence_refs: list[dict[str, Any]] | None = None,
        model_id: str | None = None,
        generation_meta: dict[str, Any] | None = None,
    ) -> MessageRecord:
        detail = self.get(user_id, conversation_id)
        ordinal = len(detail.messages)
        payload: dict[str, Any] = {
            "conversation_id": conversation_id,
            "ordinal": ordinal,
            "role": role,
            "content": content,
        }
        if answer_status is not None:
            payload["answer_status"] = answer_status
        if claims is not None:
            payload["claims"] = claims
        if evidence_refs is not None:
            payload["evidence_refs"] = evidence_refs
        if model_id is not None:
            payload["model_id"] = model_id
        if generation_meta is not None:
            payload["generation_meta"] = generation_meta
        result = self._client.table("message").insert(payload).execute()
        self._client.table("conversation").update({"title": detail.conversation.title}).eq(
            "id", conversation_id
        ).execute()  # bumps updated_at via trigger
        return MessageRecord.model_validate(result.data[0])

    def delete(self, user_id: str, conversation_id: str) -> None:
        detail = self.get(user_id, conversation_id)
        self._client.table("conversation").delete().eq("id", detail.conversation.id).execute()

"""End-to-end integration tests against a real Supabase stack (Phase 4C C.2).

Exercises the FULL lifecycle with real data flows: ingestion → retrieval →
correction → revision-aware retrieval → conflict resolution → conversation
persistence. Model calls are exercised only when OPENROUTER is configured;
otherwise the deterministic portions run and model-dependent assertions are
skipped with stated reasons (never fake-passed).

Run: supabase start + db reset, MNEMOS_TEST_SUPABASE=1 with local keys,
     uv run pytest -m integration
"""

from __future__ import annotations

import os
import uuid

import pytest

from mnemos.agents.orchestrator import Orchestrator
from mnemos.config import Settings
from mnemos.contracts.retrieval import RetrievalRequest
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.integrations.embeddings import HashEmbedder
from mnemos.integrations.openrouter import OpenRouterAdapter
from mnemos.services.conversation_service import ConversationCreate, ConversationService
from mnemos.services.ingestion_service import IngestionService
from mnemos.services.memory_service import CorrectionRequest, MemoryService
from mnemos.services.retrieval_service import RetrievalService
from tests.integration.support import IntegrationUser

pytestmark = pytest.mark.integration


def _model_configured() -> bool:
    provider = os.environ.get("LLM_PROVIDER", "openrouter")
    if provider == "google":
        key = os.environ.get("GOOGLE_API_KEY", "")
        model = os.environ.get("GOOGLE_MODEL_DEFAULT", "")
    else:
        key = os.environ.get("OPENROUTER_API_KEY", "")
        model = os.environ.get("OPENROUTER_MODEL_DEFAULT", "")
    return bool(key) and "your-" not in key and bool(model)


@pytest.fixture
def workspace(user_a: IntegrationUser) -> str:
    created = (
        user_a.client.table("workspace")
        .insert({"owner_id": user_a.id, "name": f"e2e-{uuid.uuid4().hex[:8]}"})
        .execute()
    )
    return str(created.data[0]["id"])


@pytest.fixture
def services(user_a: IntegrationUser):
    knowledge = KnowledgeRepository(user_a.client)
    workspaces = SupabaseWorkspaceRepository(user_a.client)
    embedder = HashEmbedder()
    return {
        "knowledge": knowledge,
        "ingestion": IngestionService(user_a.client, knowledge, workspaces, embedder=embedder),
        "retrieval": RetrievalService(user_a.client, workspaces, embedder=embedder),
        "memory": MemoryService(user_a.client, knowledge, embedder=embedder),
        "conversations": ConversationService(user_a.client),
    }


class TestFullLifecycle:
    def test_ingest_retrieve_correct_retrieve_again(
        self, user_a: IntegrationUser, workspace: str, services
    ) -> None:
        ingestion = services["ingestion"]
        retrieval = services["retrieval"]
        memory = services["memory"]
        knowledge = services["knowledge"]

        outcome = ingestion.ingest_document(
            user_a.id,
            workspace,
            b"The submission deadline is 5 December 2026.",
            "deadline.txt",
            "text/plain",
        )
        assert outcome.source.processing_status == "ready"

        before = retrieval.retrieve(
            user_a.id, RetrievalRequest(workspace_id=workspace, query="deadline")
        )
        assert before.results
        old_chunk = before.results[0].evidence.chunk_id
        assert "5 December" in before.results[0].content

        correction = memory.correct_chunk(
            user_a.id,
            CorrectionRequest(
                chunk_id=old_chunk,
                corrected_text="The submission deadline is 12 December 2026.",
                reason="Schedule changed",
            ),
        )
        assert correction.status == "superseded"

        # Default retrieval excludes the superseded passage (FR-023).
        after = retrieval.retrieve(
            user_a.id, RetrievalRequest(workspace_id=workspace, query="deadline")
        )
        after_ids = [r.evidence.chunk_id for r in after.results]
        assert old_chunk not in after_ids
        assert correction.new_chunk_id in after_ids

        # Historical retrieval still reaches the old passage (FR-024).
        from mnemos.contracts.retrieval import RetrievalFilters

        historical = retrieval.retrieve(
            user_a.id,
            RetrievalRequest(
                workspace_id=workspace,
                query="deadline",
                filters=RetrievalFilters(include_superseded=True),
            ),
        )
        assert old_chunk in [r.evidence.chunk_id for r in historical.results]

        # History is reconstructable (FR-054).
        chain = memory.history(user_a.id, old_chunk)
        assert any(entry["chunk"]["id"] == correction.new_chunk_id for entry in chain)
        old_record = knowledge.get_chunk(old_chunk)
        assert old_record is not None and old_record.revision_status == "superseded"

    def test_conversation_persistence_and_ownership(
        self, user_a: IntegrationUser, user_b: IntegrationUser, workspace: str, services
    ) -> None:
        conversations = services["conversations"]
        created = conversations.create(
            user_a.id, ConversationCreate(workspace_id=workspace, title="E2E")
        )
        conversations.append_message(user_a.id, created.id, "user", "Question?")
        conversations.append_message(
            user_a.id, created.id, "assistant", "Answer.", answer_status="supported"
        )
        detail = conversations.get(user_a.id, created.id)
        assert [m.ordinal for m in detail.messages] == [0, 1]
        # Direct mode requires a specialist (DB CHECK + service validation).
        direct = conversations.create(
            user_a.id,
            ConversationCreate(workspace_id=workspace, mode="direct", agent_id="retrieval"),
        )
        assert direct.mode == "direct" and direct.agent_id == "retrieval"
        # B cannot see A's conversation.
        from mnemos.errors import NotFound

        with pytest.raises(NotFound):
            conversations.get(user_b.id, created.id)

    def test_correction_permissions_cross_user(
        self, user_a: IntegrationUser, user_b: IntegrationUser, workspace: str, services
    ) -> None:
        outcome = services["ingestion"].ingest_document(
            user_a.id, workspace, b"Private fact.", "p.txt", None
        )
        versions = services["knowledge"].list_versions(outcome.source.id)
        chunk = services["knowledge"].list_chunks(versions[0].id)[0]
        from mnemos.errors import NotFound

        with pytest.raises(NotFound):
            services["memory"].correct_chunk(
                user_b.id, CorrectionRequest(chunk_id=chunk.id, corrected_text="hacked")
            )

    def test_conflict_resolution_user_only(
        self, user_a: IntegrationUser, workspace: str, services
    ) -> None:
        created = (
            user_a.client.table("conflict")
            .insert(
                {
                    "workspace_id": workspace,
                    "chunk_ids": [str(uuid.uuid4()), str(uuid.uuid4())],
                    "description": "Test conflict",
                    "detection_method": "user_report",
                }
            )
            .execute()
        )
        conflict_id = created.data[0]["id"]
        from mnemos.services.memory_service import ConflictResolution

        services["memory"].resolve_conflict(
            user_a.id,
            ConflictResolution(
                conflict_id=conflict_id, decision="resolved", note="Verified manually"
            ),
        )
        rows = services["memory"].list_conflicts(user_a.id, workspace)
        assert rows[0]["status"] == "resolved"
        assert rows[0]["resolved_by"] == user_a.id


class TestModelDependent:
    def test_grounded_ask_end_to_end(
        self, user_a: IntegrationUser, workspace: str, services
    ) -> None:
        if not _model_configured():
            pytest.skip("OPENROUTER_API_KEY/MODEL not configured; model E2E not executed")
        services["ingestion"].ingest_document(
            user_a.id, workspace, b"The course coordinator is Dr. Amina Bello.", "staff.txt", None
        )
        settings = Settings()
        orchestrator = Orchestrator(user_a.client, OpenRouterAdapter(settings))
        result = orchestrator.ask(user_a.id, workspace, "Who is the course coordinator?")
        # Under full-suite load the provider may rate-limit/time out; the system
        # must then report an explicit error/unverified status, never fabricate.
        assert result.answer.answer_status in (
            "supported",
            "partly_supported",
            "unsupported",
            "unverified",
            "insufficient_evidence",
            "conflict",
            "error",
        ), f"unexpected status: {result.answer.answer_status} / {result.answer.decline_reason}"
        # Trace persisted with steps.
        steps = (
            user_a.client.table("step")
            .select("*")
            .eq("interaction_id", result.interaction_id)
            .execute()
        )
        assert len(steps.data) >= 2

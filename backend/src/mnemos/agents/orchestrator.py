"""MNEMOS orchestrator (Phase 4B, blueprint §4.3/§7.2, FR-060).

Deterministic control flow written in application code:
  validate → retrieve → generate → verify → apply status → persist trace.
A model never chooses the control path. Only the components needed for the
request are invoked. Every step is recorded (FR-062/063) with references,
not raw document text (NFR-010).

Direct specialist conversations route to the same controlled services with
the same authorization/provenance boundaries (directive B.9).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from typing import Any

from supabase import Client

from mnemos.contracts.generation import AnswerStatus, GroundedAnswer, VerifiedClaim
from mnemos.contracts.retrieval import RetrievalRequest, RetrievalResponse
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.errors import DomainError
from mnemos.integrations.openrouter import OpenRouterAdapter
from mnemos.logging import get_logger
from mnemos.services.conversation_service import (
    AgentId,
    ConversationCreate,
    ConversationService,
)
from mnemos.services.generation_service import GenerationService
from mnemos.services.retrieval_service import RetrievalService
from mnemos.services.verification_service import VerificationService

_logger = get_logger("mnemos.orchestrator")


@dataclass
class OrchestrationResult:
    answer: GroundedAnswer
    interaction_id: str
    retrieval: RetrievalResponse


def derive_answer_status(
    claims: list[VerifiedClaim], verification_failed: bool, has_conflicts: bool
) -> AnswerStatus:
    """Rule-based status derivation — never a model confidence score (C.6)."""
    if has_conflicts:
        return "conflict"
    if verification_failed or not claims:
        return "unverified"
    verdicts = {c.verdict for c in claims}
    if verdicts == {"supported"}:
        return "supported"
    if "supported" in verdicts or "partially_supported" in verdicts:
        return "partly_supported"
    if verdicts <= {"contradicted", "unsupported"}:
        return "unsupported"
    return "unverified"


class Orchestrator:
    def __init__(self, client: Client, adapter: OpenRouterAdapter) -> None:
        self._client = client
        self._knowledge = KnowledgeRepository(client)
        self._workspaces = SupabaseWorkspaceRepository(client)
        self._retrieval = RetrievalService(client, self._workspaces)
        self._generation = GenerationService(adapter)
        self._verification = VerificationService(adapter, self._knowledge)
        self._conversations = ConversationService(client)

    def ask(
        self,
        user_id: str,
        workspace_id: str,
        question: str,
        conversation_id: str | None = None,
        mode: str = "orchestrated",
        agent_id: AgentId | None = None,
        baseline: bool = False,
    ) -> OrchestrationResult:
        interaction_id = str(uuid.uuid4())
        start = time.perf_counter()
        steps: list[dict[str, Any]] = []

        def record(
            component: str,
            operation: str,
            status: str,
            inputs_ref: dict[str, Any] | None = None,
            outputs_ref: dict[str, Any] | None = None,
            model_id: str | None = None,
            usage: dict[str, Any] | None = None,
            error_code: str | None = None,
            duration_ms: int | None = None,
        ) -> None:
            steps.append(
                {
                    "id": str(uuid.uuid4()),
                    "interaction_id": interaction_id,
                    "ordinal": len(steps),
                    "component": component,
                    "operation": operation,
                    "status": status,
                    "inputs_ref": inputs_ref,
                    "outputs_ref": outputs_ref,
                    "model_id": model_id,
                    "usage": usage,
                    "error_code": error_code,
                    "duration_ms": duration_ms,
                }
            )

        # Step 1: validate + scope (deterministic).
        record(
            "orchestrator",
            "validate",
            "ok",
            inputs_ref={
                "workspace_id": workspace_id,
                "mode": mode,
                "agent_id": agent_id,
                "baseline": baseline,
            },
        )

        # Step 2: retrieval specialist (deterministic + embedding).
        retrieval = self._retrieval.retrieve(
            user_id, RetrievalRequest(workspace_id=workspace_id, query=question)
        )
        record(
            "retrieval",
            "hybrid_search",
            "ok" if retrieval.results else "skipped",
            outputs_ref={
                "result_count": len(retrieval.results),
                "chunk_ids": [r.evidence.chunk_id for r in retrieval.results],
                "empty_reason": retrieval.empty_reason,
            },
        )

        if not retrieval.results:
            answer = GroundedAnswer(
                answer_text=retrieval.empty_reason or "Insufficient evidence.",
                claims=[],
                answer_status="insufficient_evidence",
                evidence_refs=[],
                model_id=None,
                decline_reason=retrieval.empty_reason,
            )
            self._persist(
                user_id,
                workspace_id,
                conversation_id,
                question,
                answer,
                interaction_id,
                steps,
                start,
                mode,
                agent_id,
            )
            return OrchestrationResult(answer, interaction_id, retrieval)

        # Baseline path: same retrieval, plain generation, NO verification.
        if baseline:
            text, model_result = self._generation.generate_baseline(question, retrieval.results)
            record(
                "generation",
                "baseline_rag",
                "ok",
                model_id=model_result.model_id or None,
                usage=model_result.usage.__dict__,
                duration_ms=model_result.duration_ms,
            )
            answer = GroundedAnswer(
                answer_text=text,
                claims=[],
                answer_status="unverified",
                evidence_refs=[r.evidence.model_dump(mode="json") for r in retrieval.results],
                model_id=model_result.model_id or None,
                generation_meta={"baseline": True, **model_result.settings},
            )
            self._persist(
                user_id,
                workspace_id,
                conversation_id,
                question,
                answer,
                interaction_id,
                steps,
                start,
                mode,
                agent_id,
            )
            return OrchestrationResult(answer, interaction_id, retrieval)

        # Step 3: grounded generation (model call, schema-validated).
        try:
            generated, gen_result = self._generation.generate_grounded(question, retrieval.results)
            record(
                "generation",
                "grounded_claims",
                "ok",
                model_id=gen_result.model_id,
                usage=gen_result.usage.__dict__,
                outputs_ref={"claim_count": len(generated.claims), "declined": generated.declined},
                duration_ms=gen_result.duration_ms,
            )
        except DomainError as exc:
            record("generation", "grounded_claims", "error", error_code=exc.code)
            answer = GroundedAnswer(
                answer_text="The answer could not be generated.",
                claims=[],
                answer_status="error",
                evidence_refs=[],
                model_id=None,
                decline_reason=exc.message,
            )
            self._persist(
                user_id,
                workspace_id,
                conversation_id,
                question,
                answer,
                interaction_id,
                steps,
                start,
                mode,
                agent_id,
            )
            return OrchestrationResult(answer, interaction_id, retrieval)

        if generated.declined:
            answer = GroundedAnswer(
                answer_text=generated.decline_reason or "Insufficient evidence.",
                claims=[],
                answer_status="insufficient_evidence",
                evidence_refs=[],
                model_id=gen_result.model_id,
                decline_reason=generated.decline_reason,
            )
            self._persist(
                user_id,
                workspace_id,
                conversation_id,
                question,
                answer,
                interaction_id,
                steps,
                start,
                mode,
                agent_id,
            )
            return OrchestrationResult(answer, interaction_id, retrieval)

        # Step 4: verification specialist (separate model call, resolved evidence).
        verified, conflicts, failed = self._verification.verify(generated.claims, workspace_id)
        record(
            "verification",
            "claim_support",
            "error" if failed else "ok",
            model_id=self._verification.last_model_id,
            usage=(
                self._verification.last_usage.__dict__
                if self._verification.last_usage is not None
                else None
            ),
            duration_ms=self._verification.last_duration_ms,
            outputs_ref={
                "verdicts": {c.claim_id: c.verdict for c in verified},
                "conflict_count": len(conflicts),
            },
        )

        # Persist candidate conflicts (reported, never auto-resolved).
        for conflict in conflicts:
            try:
                self._client.table("conflict").insert(
                    {
                        "workspace_id": workspace_id,
                        "chunk_ids": conflict.evidence_ids,
                        "description": conflict.description,
                        "detection_method": "verification",
                    }
                ).execute()
            except Exception:
                _logger.exception("Could not persist candidate conflict")

        # Step 5: rule-based status + assembly.
        status = derive_answer_status(verified, failed, bool(conflicts))
        answer_text = " ".join(c.claim_text for c in verified)
        cited_ids = {eid for c in verified for eid in c.evidence_ids}
        answer = GroundedAnswer(
            answer_text=answer_text,
            claims=verified,
            answer_status=status,
            evidence_refs=[
                r.evidence.model_dump(mode="json")
                for r in retrieval.results
                if r.evidence.chunk_id in cited_ids
            ],
            model_id=gen_result.model_id,
            generation_meta=gen_result.settings,
        )
        record("orchestrator", "assemble", "ok", outputs_ref={"answer_status": status})
        self._persist(
            user_id,
            workspace_id,
            conversation_id,
            question,
            answer,
            interaction_id,
            steps,
            start,
            mode,
            agent_id,
        )
        return OrchestrationResult(answer, interaction_id, retrieval)

    def _persist(
        self,
        user_id: str,
        workspace_id: str,
        conversation_id: str | None,
        question: str,
        answer: GroundedAnswer,
        interaction_id: str,
        steps: list[dict[str, Any]],
        start: float,
        mode: str,
        agent_id: AgentId | None,
    ) -> None:
        duration_ms = int((time.perf_counter() - start) * 1000)
        try:
            if conversation_id is None:
                conversation = self._conversations.create(
                    user_id,
                    ConversationCreate(
                        workspace_id=workspace_id,
                        mode="direct"
                        if mode == "direct" and agent_id in ("retrieval", "memory", "verification")
                        else "orchestrated",
                        agent_id=agent_id,
                        title=question[:80],
                    ),
                )
                conversation_id = conversation.id
            self._conversations.append_message(user_id, conversation_id, "user", question)
            self._conversations.append_message(
                user_id,
                conversation_id,
                "assistant",
                answer.answer_text,
                answer_status=answer.answer_status,
                claims=[c.model_dump(mode="json") for c in answer.claims],
                evidence_refs=answer.evidence_refs,
                model_id=answer.model_id,
                generation_meta=answer.generation_meta,
            )
            self._client.table("interaction").insert(
                {
                    "id": interaction_id,
                    "workspace_id": workspace_id,
                    "conversation_id": conversation_id,
                    "request_type": "question",
                    "status": answer.answer_status,
                    "duration_ms": duration_ms,
                }
            ).execute()
            self._client.table("step").insert(steps).execute()
        except Exception:
            # Trace persistence failure must not fabricate success, but the
            # computed answer is still returned with its explicit status.
            _logger.exception("Trace persistence failed for interaction %s", interaction_id)

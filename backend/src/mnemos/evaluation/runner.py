"""Reproducible evaluation runner (Phase 4C).

Requires a LIVE Supabase stack and a configured OpenRouter model; refuses to
run otherwise (no fabricated results). Ingests the synthetic corpus into a
fresh evaluation workspace, applies the controlled revision (syllabus v2
supersedes v1's deadline chunk), runs BOTH systems on identical cases, and
writes actual measurements + full configuration to a JSON report.

Usage (from backend/, with env configured):
    uv run python -m mnemos.evaluation.runner --report ../evaluation_report.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from supabase import create_client

from mnemos.agents.orchestrator import Orchestrator
from mnemos.config import Settings
from mnemos.contracts.generation import GroundedAnswer
from mnemos.contracts.retrieval import RetrievalRequest
from mnemos.contracts.workspace import WorkspaceCreate
from mnemos.db.knowledge_repository import KnowledgeRepository
from mnemos.db.supabase_repositories import SupabaseWorkspaceRepository
from mnemos.errors import DomainError
from mnemos.evaluation.corpus import DATASET_VERSION, DOCUMENTS, eval_cases
from mnemos.evaluation.metrics import aggregate, retrieval_metrics
from mnemos.evaluation.scoring import CaseScore, aggregate_scores, score_case
from mnemos.integrations.openrouter import OpenRouterAdapter
from mnemos.services.ingestion_service import IngestionService
from mnemos.services.retrieval_service import RetrievalService


def _require_env() -> Settings:
    settings = Settings()
    if not settings.supabase_configured:
        raise SystemExit("SUPABASE_URL/ANON_KEY not configured; evaluation needs a live stack.")
    if not settings.llm_configured or not settings.llm_model_default:
        raise SystemExit(
            f"Provider '{settings.llm_provider}' needs an API key and a default model."
        )
    if not settings.supabase_service_key.get_secret_value():
        raise SystemExit("SUPABASE_SERVICE_KEY required to provision the evaluation user.")
    return settings


def _git_rev() -> str:
    try:
        output = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],  # noqa: S607 - git resolved from PATH
            text=True,
        )
        return output.strip()
    except Exception:
        return "unknown"


def _usage_totals(steps: list[dict[str, Any]]) -> tuple[int, int, int]:
    model_calls = sum(1 for s in steps if s.get("model_id"))
    prompt = 0
    completion = 0
    for step in steps:
        usage = step.get("usage")
        if isinstance(usage, dict):
            prompt += int(usage.get("prompt_tokens", 0))
            completion += int(usage.get("completion_tokens", 0))
    return model_calls, prompt, completion


def run(report_path: Path, k: int = 5) -> None:
    settings = _require_env()
    admin = create_client(settings.supabase_url, settings.supabase_service_key.get_secret_value())
    email = f"mnemos-eval-{uuid.uuid4().hex[:10]}@example.test"
    password = f"Eval-{uuid.uuid4().hex}"
    user = admin.auth.admin.create_user(
        {"email": email, "password": password, "email_confirm": True}
    )
    user_id = user.user.id
    client = create_client(settings.supabase_url, settings.supabase_anon_key.get_secret_value())
    session = client.auth.sign_in_with_password({"email": email, "password": password})
    if session.session is None:
        raise SystemExit("Could not sign in the evaluation user.")
    client.postgrest.auth(session.session.access_token)

    knowledge = KnowledgeRepository(client)
    workspaces = SupabaseWorkspaceRepository(client)
    ingestion = IngestionService(client, knowledge, workspaces)
    adapter = OpenRouterAdapter(settings)
    orchestrator = Orchestrator(client, adapter)
    retrieval = RetrievalService(client, workspaces)

    workspace = workspaces.create(user_id, WorkspaceCreate(name=f"eval-{uuid.uuid4().hex[:6]}"))
    ws_id = workspace.id

    doc_chunks: dict[str, list[str]] = {}
    for doc in DOCUMENTS:
        outcome = ingestion.ingest_document(
            user_id, ws_id, doc.text.encode(), doc.filename, "text/plain"
        )
        versions = knowledge.list_versions(outcome.source.id)
        doc_chunks[doc.doc_id] = [c.id for c in knowledge.list_chunks(versions[0].id)]

    def chunk_content(chunk_id: str) -> str:
        record = knowledge.get_chunk(chunk_id)
        return record.content if record else ""

    # Controlled revision: v2's deadline chunk supersedes v1's deadline chunk.
    v1_deadline = next(
        cid for cid in doc_chunks["syllabus-v1"] if "5 December" in chunk_content(cid)
    )
    v2_deadline = next(
        cid for cid in doc_chunks["syllabus-v2"] if "12 December" in chunk_content(cid)
    )
    knowledge.update_chunk_status(v1_deadline, "superseded", v2_deadline)
    client.table("revision_link").insert(
        {
            "from_chunk": v2_deadline,
            "to_chunk": v1_deadline,
            "relation": "supersedes",
            "origin": "version_succession",
            "created_by": user_id,
        }
    ).execute()

    cases = eval_cases("eval")
    systems = {"mnemos": False, "baseline": True}
    results: dict[str, list[CaseScore]] = {"mnemos": [], "baseline": []}
    retrieval_scores = []

    for system, baseline in systems.items():
        for case in cases:
            start = time.perf_counter()
            try:
                ask_result = orchestrator.ask(user_id, ws_id, case.question, baseline=baseline)
                answer = ask_result.answer
                interaction_id = ask_result.interaction_id
            except DomainError as exc:
                # Provider failure (rate limit / timeout / unavailable): record an
                # explicit error outcome, never crash or fabricate success.
                answer = GroundedAnswer(
                    answer_text="",
                    claims=[],
                    answer_status="error",
                    evidence_refs=[],
                    model_id=None,
                    decline_reason=exc.message,
                )
                interaction_id = None
            latency_ms = int((time.perf_counter() - start) * 1000)
            steps: list[dict[str, Any]] = []
            if interaction_id:
                steps_result = (
                    client.table("step")
                    .select("usage,model_id")
                    .eq("interaction_id", interaction_id)
                    .execute()
                )
                steps = [dict(s) for s in steps_result.data if isinstance(s, dict)]
            model_calls, prompt_tokens, completion_tokens = _usage_totals(steps)
            results[system].append(
                score_case(
                    case,
                    answer,
                    latency_ms,
                    model_calls,
                    prompt_tokens,
                    completion_tokens,
                )
            )
            # Pace requests to respect free-tier provider rate limits.
            time.sleep(2.0)
            if system == "mnemos":
                relevant = {cid for d in case.relevant_doc_ids for cid in doc_chunks.get(d, [])}
                if relevant:
                    rr = retrieval.retrieve(
                        user_id,
                        RetrievalRequest(workspace_id=ws_id, query=case.question, limit=k),
                    )
                    ranked = [r.evidence.chunk_id for r in rr.results]
                    retrieval_scores.append(retrieval_metrics(ranked, relevant, k))

    report = {
        "dataset_version": DATASET_VERSION,
        "executed_at": datetime.now(UTC).isoformat(),
        "git_rev": _git_rev(),
        "configuration": {
            "generation_model": settings.llm_model_default,
            "model_provider": settings.llm_provider,
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
            "chunking": {"method": "paragraph-window-v1", "chunk_size": 1200, "overlap": 200},
            "retrieval": {"strategy": "rrf(k=60)", "k": k, "relevance_floor": 0.30},
            "workspace_id": ws_id,
        },
        "systems": {name: aggregate_scores(scores) for name, scores in results.items()},
        "retrieval_quality": aggregate(retrieval_scores),
        "per_case": {name: [s.__dict__ for s in scores] for name, scores in results.items()},
        "notes": [
            "Baseline = same corpus/retrieval/model, plain generation, "
            "no verification/revision instructions.",
            "Revision scenario uses explicit supersession of the v1 deadline chunk.",
            "Cost not computed: provider pricing not recorded; token counts are actual usage.",
        ],
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    admin.auth.admin.delete_user(user_id)
    print(f"Evaluation complete: {report_path}")
    print(json.dumps(report["systems"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=Path("evaluation_report.json"))
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    run(args.report, args.k)

"""End-to-end pipeline test with the REAL local embedding model (Phase 2C gate).

Marked `slow`: loads the ONNX embedding model (CPU, ADR-016). Verifies the
actual embedding adapter produces 384-d normalized vectors and that a real
document flows through extraction → chunking → embedding with provenance
intact. No database: persistence mechanics are covered by unit fakes +
integration.
"""

from __future__ import annotations

import math

import pytest

from mnemos.integrations.embeddings import EMBEDDING_DIMENSIONS, LocalEmbedder
from mnemos.services.chunking import ChunkingConfig, chunk_text
from mnemos.services.extraction import PlainTextExtractor

pytestmark = pytest.mark.slow


class TestLocalEmbedder:
    def test_dimensions_and_normalization(self) -> None:
        embedder = LocalEmbedder()
        vectors = embedder.embed(["The deadline is Friday.", "Submit via the portal."])
        assert len(vectors) == 2
        for vector in vectors:
            assert len(vector) == EMBEDDING_DIMENSIONS == 384
            norm = math.sqrt(sum(x * x for x in vector))
            assert abs(norm - 1.0) < 1e-4

    def test_semantic_similarity_sane(self) -> None:
        embedder = LocalEmbedder()
        a, b, c = embedder.embed(
            [
                "The submission deadline is Friday.",
                "Due date for submission: Friday.",
                "The cafeteria serves lunch at noon.",
            ]
        )

        def dot(x: list[float], y: list[float]) -> float:
            return sum(i * j for i, j in zip(x, y, strict=True))

        assert dot(a, b) > dot(a, c)

    def test_empty_input_rejected(self) -> None:
        from mnemos.integrations.embeddings import EmbeddingError

        with pytest.raises(EmbeddingError):
            LocalEmbedder().embed(["  "])

    def test_full_pipeline_provenance(self) -> None:
        text = (
            "Course SWE401 meets on Mondays.\n\n"
            "The final project deadline is 12 December 2026.\n\n"
            "Submit the report through the department portal before midnight."
        )
        extraction = PlainTextExtractor().extract(text.encode("utf-8"), "course.md")
        drafts = chunk_text(
            extraction.text, extraction.pages, ChunkingConfig(chunk_size=200, overlap=40)
        )
        assert drafts
        vectors = LocalEmbedder().embed([d.content for d in drafts])
        assert len(vectors) == len(drafts)
        for draft, vector in zip(drafts, vectors, strict=True):
            assert extraction.text[draft.start_offset : draft.end_offset] == draft.content
            assert len(vector) == 384
            assert draft.content_hash

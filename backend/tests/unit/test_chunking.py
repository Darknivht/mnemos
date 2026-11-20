"""Chunking tests (Phase 2C, FR-015/016, SC-2, NFR-007).

The core invariant: text[start:end] == chunk.content for EVERY chunk.
"""

from __future__ import annotations

import pytest

from mnemos.services.chunking import ChunkingConfig, chunk_text
from mnemos.services.extraction import PageSpan


def assert_offsets(text: str, drafts: list) -> None:
    for draft in drafts:
        assert text[draft.start_offset : draft.end_offset] == draft.content, (
            f"offset reconstruction failed for chunk {draft.ordinal}"
        )


class TestBasics:
    def test_empty_text_yields_no_chunks(self) -> None:
        assert chunk_text("") == []
        assert chunk_text("   \n\n  ") == []

    def test_short_text_single_chunk(self) -> None:
        text = "A short note about deadlines."
        drafts = chunk_text(text)
        assert len(drafts) == 1
        assert drafts[0].content == text
        assert drafts[0].start_offset == 0
        assert drafts[0].end_offset == len(text)
        assert drafts[0].page_label is None  # honest: notes have no pages

    def test_offsets_reconstruct_multi_paragraph(self) -> None:
        text = "\n\n".join(f"Paragraph {i} with some content about topic {i}." for i in range(30))
        drafts = chunk_text(text, config=ChunkingConfig(chunk_size=300, overlap=50))
        assert len(drafts) > 1
        assert_offsets(text, drafts)
        assert [d.ordinal for d in drafts] == list(range(len(drafts)))

    def test_chunk_size_bounded(self) -> None:
        text = "word " * 2000  # one giant paragraph, no sentence ends
        cfg = ChunkingConfig(chunk_size=500, overlap=100)
        drafts = chunk_text(text, config=cfg)
        assert all(len(d.content) <= cfg.chunk_size for d in drafts)
        assert_offsets(text, drafts)

    def test_sentence_boundary_preference(self) -> None:
        sentences = "This is sentence one. This is sentence two. This is sentence three. " * 10
        drafts = chunk_text(sentences.strip(), config=ChunkingConfig(chunk_size=200, overlap=0))
        assert_offsets(sentences.strip(), drafts)
        # Most chunks should end at sentence boundaries.
        ends_at_sentence = sum(1 for d in drafts[:-1] if d.content.rstrip().endswith("."))
        assert ends_at_sentence >= len(drafts) // 2

    def test_deterministic(self) -> None:
        text = "\n\n".join(
            f"Para {i}: identical input must give identical output." for i in range(20)
        )
        first = chunk_text(text, config=ChunkingConfig(chunk_size=250, overlap=40))
        second = chunk_text(text, config=ChunkingConfig(chunk_size=250, overlap=40))
        assert first == second

    def test_content_hash_recorded(self) -> None:
        drafts = chunk_text("Some content here.")
        assert len(drafts[0].content_hash) == 64


class TestOverlap:
    def test_overlap_present_between_windows(self) -> None:
        text = "\n\n".join(
            f"Paragraph number {i} contains distinctive words {i}." for i in range(40)
        )
        cfg = ChunkingConfig(chunk_size=300, overlap=80)
        drafts = chunk_text(text, config=cfg)
        assert len(drafts) > 2
        assert_offsets(text, drafts)
        overlapping = sum(
            1 for a, b in zip(drafts, drafts[1:], strict=False) if b.start_offset < a.end_offset
        )
        assert overlapping > 0

    def test_zero_overlap_valid(self) -> None:
        text = "\n\n".join(f"Para {i}." for i in range(50))
        drafts = chunk_text(text, config=ChunkingConfig(chunk_size=150, overlap=0))
        assert_offsets(text, drafts)


class TestPageLabels:
    def test_labels_resolved_from_spans(self) -> None:
        text = "Page one text here.\n\nPage two text here."
        spans = [
            PageSpan(label="p. 1", start=0, end=19),
            PageSpan(label="p. 2", start=21, end=len(text)),
        ]
        drafts = chunk_text(text, spans, config=ChunkingConfig(chunk_size=100, overlap=0))
        labels = {d.page_label for d in drafts}
        assert "p. 1" in labels or "p. 2" in labels
        assert_offsets(text, drafts)


class TestConfigValidation:
    def test_invalid_sizes_rejected(self) -> None:
        with pytest.raises(ValueError):
            ChunkingConfig(chunk_size=50)
        with pytest.raises(ValueError):
            ChunkingConfig(chunk_size=200, overlap=200)
        with pytest.raises(ValueError):
            ChunkingConfig(chunk_size=200, overlap=-1)

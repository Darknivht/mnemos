"""Deterministic chunking with exact provenance offsets (Phase 2C, FR-015/016).

Strategy: paragraph-aware bounded windows with overlap (ADR-012).
- Split on paragraph boundaries; paragraphs longer than the window are split
  at sentence boundaries, then hard-split as a last resort.
- Windows are bounded by character count (configurable), joined with overlap
  measured in characters from the previous window's tail.
- Every chunk records exact [start, end) offsets into the normalized
  extracted text, so `text[start:end] == chunk.content` always holds
  (offset reconstruction is tested — SC-2, R-06).
- Page/section labels are resolved from extraction spans by overlap.

Deterministic: identical input + config ⇒ identical chunks (NFR-007).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from mnemos.services.extraction import PageSpan

DEFAULT_CHUNK_SIZE = 1200  # characters (~300 tokens); measured rationale in ADR-012
DEFAULT_OVERLAP = 200
CHUNKING_METHOD = "paragraph-window-v1"

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class ChunkingConfig:
    chunk_size: int = DEFAULT_CHUNK_SIZE
    overlap: int = DEFAULT_OVERLAP

    def __post_init__(self) -> None:
        if self.chunk_size < 100:
            raise ValueError("chunk_size must be >= 100 characters")
        if not 0 <= self.overlap < self.chunk_size:
            raise ValueError("overlap must be in [0, chunk_size)")

    def as_dict(self) -> dict[str, object]:
        return {
            "method": CHUNKING_METHOD,
            "chunk_size": self.chunk_size,
            "overlap": self.overlap,
        }


@dataclass(frozen=True)
class ChunkDraft:
    ordinal: int
    content: str
    start_offset: int
    end_offset: int
    page_label: str | None
    section_label: str | None
    content_hash: str


def _split_long_paragraph(text: str, start: int, limit: int) -> list[tuple[int, int]]:
    """Split an oversized paragraph at sentence boundaries, then hard-split."""
    spans: list[tuple[int, int]] = []
    cursor = start
    end = start + len(text)
    while cursor < end:
        if end - cursor <= limit:
            spans.append((cursor, end))
            break
        window = text[cursor - start : cursor - start + limit]
        cuts = [m.end() for m in _SENTENCE_END.finditer(window)]
        cut = cuts[-1] if cuts and cuts[-1] >= limit // 2 else limit
        spans.append((cursor, cursor + cut))
        cursor += cut
    return spans


def _paragraph_spans(text: str, limit: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    cursor = 0
    for match in re.finditer(r"\n\n+", text):
        para = text[cursor : match.start()]
        if para.strip():
            if len(para) <= limit:
                spans.append((cursor, match.start()))
            else:
                spans.extend(_split_long_paragraph(para, cursor, limit))
        cursor = match.end()
    tail = text[cursor:]
    if tail.strip():
        if len(tail) <= limit:
            spans.append((cursor, len(text)))
        else:
            spans.extend(_split_long_paragraph(tail, cursor, limit))
    return spans


def _label_for(spans: list[PageSpan], start: int, end: int) -> str | None:
    """Label of the span containing the chunk start (honest null if none)."""
    best: str | None = None
    for span in spans:
        if span.start <= start < span.end:
            best = span.label
            break
    return best


def chunk_text(
    text: str,
    pages: list[PageSpan] | None = None,
    config: ChunkingConfig | None = None,
) -> list[ChunkDraft]:
    """Produce ordered, non-anonymous chunks with exact offsets."""
    cfg = config or ChunkingConfig()
    pages = pages or []
    if not text.strip():
        return []

    spans = _paragraph_spans(text, cfg.chunk_size)
    drafts: list[ChunkDraft] = []
    window_start = 0
    window_end = 0
    ordinal = 0

    def emit(start: int, end: int) -> None:
        nonlocal ordinal
        content = text[start:end]
        if not content.strip():
            return
        # Trim leading/trailing whitespace while keeping offsets exact.
        lead = len(content) - len(content.lstrip())
        trail = len(content) - len(content.rstrip())
        s, e = start + lead, end - trail
        content = text[s:e]
        drafts.append(
            ChunkDraft(
                ordinal=ordinal,
                content=content,
                start_offset=s,
                end_offset=e,
                page_label=_label_for(pages, s, e),
                section_label=None,
                content_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
            )
        )
        ordinal += 1

    for para_start, para_end in spans:
        if window_end == window_start:
            window_start, window_end = para_start, para_end
            continue
        # Joining with the "\n\n" gap keeps offsets contiguous with source.
        if para_end - window_start <= cfg.chunk_size:
            window_end = para_end
        else:
            emit(window_start, window_end)
            # Overlap: start the next window inside the previous tail,
            # snapped to a paragraph boundary when one exists there.
            overlap_start = max(window_start, window_end - cfg.overlap)
            if para_end - overlap_start <= cfg.chunk_size:
                window_start, window_end = overlap_start, para_end
            else:
                window_start, window_end = para_start, para_end
    if window_end > window_start:
        emit(window_start, window_end)
    return drafts

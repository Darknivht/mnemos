"""Text extraction interface and parsers (Phase 2B, FR-012..014).

Parsers produce normalized text plus honest location metadata. The interface
allows new formats without rewriting the ingestion service. PDFs preserve
page associations; notes/text use character offsets only (page_label null).

All parsers treat input as untrusted data: no execution, bounded sizes,
explicit typed failures for empty/corrupt/encrypted content.
"""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Protocol

from mnemos.errors import ValidationFailure

MAX_EXTRACTED_CHARS = 2_000_000  # ~2 MB of text; explicit rejection beyond this


@dataclass(frozen=True)
class PageSpan:
    """Character range of one page/section within the normalized text."""

    label: str
    start: int
    end: int


@dataclass
class ExtractionResult:
    text: str
    pages: list[PageSpan] = field(default_factory=list)
    meta: dict[str, object] = field(default_factory=dict)


class Extractor(Protocol):
    media_types: tuple[str, ...]

    def extract(self, data: bytes, filename: str) -> ExtractionResult: ...


def normalize_text(raw: str) -> str:
    """Normalize encoding artefacts and whitespace, preserving paragraphs."""
    text = unicodedata.normalize("NFC", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ").replace("\ufeff", "")
    # Collapse runs of spaces/tabs but keep paragraph breaks (FR-013).
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class PlainTextExtractor:
    media_types: tuple[str, ...] = ("text/plain", "text/markdown")

    def extract(self, data: bytes, filename: str) -> ExtractionResult:
        try:
            raw = data.decode("utf-8")
        except UnicodeDecodeError:
            try:
                raw = data.decode("cp1252")
            except UnicodeDecodeError as exc:
                raise ValidationFailure("Text encoding is not supported (expected UTF-8).") from exc
        text = normalize_text(raw)
        if not text:
            raise ValidationFailure("The document contains no extractable text.")
        if len(text) > MAX_EXTRACTED_CHARS:
            raise ValidationFailure("The document exceeds the supported text size.")
        meta: dict[str, object] = {"parser": "plain-text"}
        pages: list[PageSpan] = []
        if filename.lower().endswith((".md", ".markdown")):
            meta["parser"] = "markdown"
            # Record heading sections as location spans (honest, best-effort).
            headings = list(re.finditer(r"^#{1,6} .+$", text, flags=re.MULTILINE))
            for i, match in enumerate(headings):
                end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
                pages.append(
                    PageSpan(
                        label=match.group(0).lstrip("# ").strip(),
                        start=match.start(),
                        end=end,
                    )
                )
        return ExtractionResult(text=text, pages=pages, meta=meta)


class PdfExtractor:
    media_types: tuple[str, ...] = ("application/pdf",)

    def extract(self, data: bytes, filename: str) -> ExtractionResult:
        from pypdf import PdfReader

        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception as exc:
                    raise ValidationFailure(
                        "The PDF is encrypted and cannot be processed."
                    ) from exc
            parts: list[str] = []
            pages: list[PageSpan] = []
            cursor = 0
            for number, page in enumerate(reader.pages, start=1):
                page_text = normalize_text(page.extract_text() or "")
                if not page_text:
                    continue
                if parts:
                    cursor += 2  # "\n\n" joiner
                start = cursor
                parts.append(page_text)
                cursor += len(page_text)
                pages.append(PageSpan(label=f"p. {number}", start=start, end=cursor))
        except ValidationFailure:
            raise
        except Exception as exc:
            raise ValidationFailure("The PDF could not be read (corrupt or unsupported).") from exc

        text = "\n\n".join(parts)
        if not text:
            raise ValidationFailure(
                "No extractable text was found in the PDF. Scanned-image PDFs are not "
                "supported (OCR is not implemented)."
            )
        if len(text) > MAX_EXTRACTED_CHARS:
            raise ValidationFailure("The document exceeds the supported text size.")
        return ExtractionResult(
            text=text,
            pages=pages,
            meta={"parser": "pypdf", "page_count": len(reader.pages)},
        )


class DocxExtractor:
    media_types: tuple[str, ...] = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    def extract(self, data: bytes, filename: str) -> ExtractionResult:
        import docx

        try:
            document = docx.Document(io.BytesIO(data))
        except Exception as exc:
            raise ValidationFailure("The DOCX file could not be read.") from exc
        paragraphs = [p.text for p in document.paragraphs]
        text = normalize_text("\n\n".join(p for p in paragraphs if p.strip()))
        if not text:
            raise ValidationFailure("The document contains no extractable text.")
        if len(text) > MAX_EXTRACTED_CHARS:
            raise ValidationFailure("The document exceeds the supported text size.")
        return ExtractionResult(text=text, meta={"parser": "python-docx"})


_EXTRACTORS: list[Extractor] = [PlainTextExtractor(), PdfExtractor(), DocxExtractor()]


def get_extractor(media_type: str) -> Extractor:
    for extractor in _EXTRACTORS:
        if media_type in extractor.media_types:
            return extractor
    raise ValidationFailure(f"Unsupported media type: {media_type}")


def sniff_media_type(data: bytes, filename: str, declared: str | None) -> str:
    """Validate content, not just the client-declared type (B.4).

    Magic-byte checks for PDF/DOCX; text formats validated by decodability.
    The declared type must agree with the sniffed type.
    """
    lowered = filename.lower()
    sniffed: str
    if data[:5] == b"%PDF-":
        sniffed = "application/pdf"
    elif data[:2] == b"PK" and lowered.endswith(".docx"):
        sniffed = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif lowered.endswith((".md", ".markdown")):
        sniffed = "text/markdown"
    elif lowered.endswith(".txt") or lowered.endswith(".text"):
        sniffed = "text/plain"
    else:
        # Try text as a last resort for extension-less uploads.
        try:
            data[:4096].decode("utf-8")
            sniffed = "text/plain"
        except UnicodeDecodeError as exc:
            raise ValidationFailure("Unsupported file type.") from exc

    if (
        declared
        and declared != sniffed
        and not (
            declared in ("text/plain", "text/markdown")
            and sniffed in ("text/plain", "text/markdown")
        )
    ):
        raise ValidationFailure("The file content does not match its declared type.")
    return sniffed

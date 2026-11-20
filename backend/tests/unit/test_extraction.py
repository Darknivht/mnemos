"""Extraction tests (Phase 2B, FR-012/013/014) with real fixture bytes."""

from __future__ import annotations

import io

import pytest

from mnemos.errors import ValidationFailure
from mnemos.services.extraction import (
    DocxExtractor,
    PdfExtractor,
    PlainTextExtractor,
    normalize_text,
    sniff_media_type,
)


def make_pdf(pages: list[str]) -> bytes:
    """Build a minimal real PDF with extractable text (no external fixtures)."""
    from pypdf import PdfWriter
    from pypdf.generic import (
        ArrayObject,
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
    )

    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        font_ref = writer._add_object(font)  # noqa: SLF001 - fixture construction
        resources = DictionaryObject(
            {
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref}),
            }
        )
        page[NameObject("/Resources")] = resources
        lines = text.split("\n")
        commands = ["BT /F1 12 Tf 72 720 Td 14 TL"]
        for line in lines:
            escaped = line.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
            commands.append(f"({escaped}) Tj T*")
        commands.append("ET")
        stream = DecodedStreamObject()
        stream.set_data("\n".join(commands).encode("latin-1"))
        page[NameObject("/Contents")] = writer._add_object(stream)  # noqa: SLF001
        _ = ArrayObject, NumberObject  # keep imports minimal
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def make_docx(paragraphs: list[str]) -> bytes:
    import docx

    document = docx.Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


class TestNormalization:
    def test_crlf_and_nbsp_normalized(self) -> None:
        assert normalize_text("a\r\nb\u00a0c") == "a\nb c"

    def test_paragraph_breaks_preserved(self) -> None:
        assert normalize_text("para one\n\n\n\npara two") == "para one\n\npara two"


class TestPlainText:
    def test_extracts_and_preserves_paragraphs(self) -> None:
        result = PlainTextExtractor().extract(b"First para.\n\nSecond para.", "note.txt")
        assert result.text == "First para.\n\nSecond para."
        assert result.meta["parser"] == "plain-text"

    def test_markdown_sections_recorded(self) -> None:
        md = b"# Title\n\nIntro text.\n\n## Section A\n\nBody A."
        result = PlainTextExtractor().extract(md, "doc.md")
        assert result.meta["parser"] == "markdown"
        labels = [span.label for span in result.pages]
        assert "Title" in labels and "Section A" in labels
        for span in result.pages:
            assert result.text[span.start : span.end]

    def test_empty_rejected(self) -> None:
        with pytest.raises(ValidationFailure, match="no extractable text"):
            PlainTextExtractor().extract(b"   \n  ", "empty.txt")

    def test_unsupported_encoding_rejected(self) -> None:
        with pytest.raises(ValidationFailure, match="encoding"):
            PlainTextExtractor().extract(b"\xff\xfe\x00\x81\x82", "bad.txt")


class TestPdf:
    def test_pages_preserved_with_labels(self) -> None:
        data = make_pdf(["Page one content.", "Page two content."])
        result = PdfExtractor().extract(data, "test.pdf")
        assert "Page one content." in result.text
        assert "Page two content." in result.text
        assert [span.label for span in result.pages] == ["p. 1", "p. 2"]
        # Offset reconstruction: spans resolve to their page text (SC-2).
        for span in result.pages:
            assert result.text[span.start : span.end].startswith("Page")

    def test_corrupt_pdf_rejected(self) -> None:
        with pytest.raises(ValidationFailure, match="could not be read"):
            PdfExtractor().extract(b"%PDF-1.4 garbage", "bad.pdf")

    def test_textless_pdf_rejected(self) -> None:
        data = make_pdf(["", ""])
        with pytest.raises(ValidationFailure, match="No extractable text"):
            PdfExtractor().extract(data, "scanned.pdf")


class TestDocx:
    def test_paragraphs_extracted(self) -> None:
        data = make_docx(["Alpha paragraph.", "Beta paragraph."])
        result = DocxExtractor().extract(data, "test.docx")
        assert "Alpha paragraph." in result.text
        assert "Beta paragraph." in result.text

    def test_corrupt_docx_rejected(self) -> None:
        with pytest.raises(ValidationFailure):
            DocxExtractor().extract(b"PK\x03\x04not-a-docx", "bad.docx")


class TestSniffing:
    def test_pdf_magic_detected(self) -> None:
        data = make_pdf(["hello"])
        assert sniff_media_type(data, "x.pdf", "application/pdf") == "application/pdf"

    def test_declared_type_mismatch_rejected(self) -> None:
        data = make_pdf(["hello"])
        with pytest.raises(ValidationFailure, match="does not match"):
            sniff_media_type(data, "x.txt", "text/plain")

    def test_markdown_by_extension(self) -> None:
        assert sniff_media_type(b"# hi", "notes.md", None) == "text/markdown"

    def test_binary_unknown_rejected(self) -> None:
        with pytest.raises(ValidationFailure, match="Unsupported"):
            sniff_media_type(b"\x00\x01\x02\xff", "mystery.bin", None)

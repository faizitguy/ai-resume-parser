"""Smoke tests that run without network access or an API key."""

import io

import pytest
from docx import Document

from app.services.parser import extract_text


def _make_docx_bytes(text: str) -> bytes:
    """Build a minimal in-memory .docx containing a single paragraph."""
    document = Document()
    document.add_paragraph(text)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def test_extract_text_reads_docx():
    """extract_text should return the text of a simple DOCX."""
    docx_bytes = _make_docx_bytes("Jane Doe — Software Engineer")
    result = extract_text("resume.docx", docx_bytes)
    assert "Jane Doe" in result
    assert "Software Engineer" in result


def test_extract_text_rejects_unsupported_extension():
    """A non PDF/DOCX file should raise a clear ValueError."""
    with pytest.raises(ValueError, match="Unsupported file type"):
        extract_text("notes.txt", b"hello world")


def test_extract_text_rejects_empty_docx():
    """A DOCX with no readable text should raise a ValueError."""
    empty_docx = _make_docx_bytes("")
    with pytest.raises(ValueError, match="Could not read any text"):
        extract_text("blank.docx", empty_docx)

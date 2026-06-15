"""File text extraction: turn an uploaded PDF/DOCX into plain text.

This module is AI-free. It works entirely from in-memory bytes (never writes to
disk) so it is easy to test and reuse. The extracted text is what the LLM service
later turns into structured data.
"""

import io

import fitz  # PyMuPDF
from docx import Document

from app.utils.logger import logger

# Extensions we know how to read, mapped to a human label for logging/errors.
_SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc"}


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract plain text from a PDF using PyMuPDF (fitz).

    Args:
        file_bytes: Raw bytes of the PDF file.

    Returns:
        The concatenated text of every page.
    """
    text_parts: list[str] = []
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text())
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract plain text from a DOCX using python-docx.

    Captures paragraph text as well as text inside tables, which resumes often
    use for layout.

    Args:
        file_bytes: Raw bytes of the DOCX file.

    Returns:
        The document text, one block per line.
    """
    document = Document(io.BytesIO(file_bytes))
    text_parts: list[str] = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text:
                    text_parts.append(cell.text)
    return "\n".join(text_parts)


def extract_text(filename: str, file_bytes: bytes) -> str:
    """Pick the right extractor based on the file extension and return text.

    Args:
        filename: Original file name (used only for its extension).
        file_bytes: Raw bytes of the file.

    Returns:
        Extracted plain text.

    Raises:
        ValueError: If the extension is unsupported, or if the file contains no
            readable text (e.g. a scanned/image-only PDF).
    """
    lowered = filename.lower()
    ext = "." + lowered.rsplit(".", 1)[-1] if "." in lowered else ""

    if ext not in _SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext or filename}'. "
            "Please upload a PDF or DOCX file."
        )

    if ext == ".pdf":
        text = extract_text_from_pdf(file_bytes)
    else:  # .docx / .doc
        text = extract_text_from_docx(file_bytes)

    if not text or not text.strip():
        raise ValueError(
            "Could not read any text from the file "
            "(it may be a scanned image PDF)."
        )

    logger.info("Extracted {} characters from {}", len(text), filename)
    return text

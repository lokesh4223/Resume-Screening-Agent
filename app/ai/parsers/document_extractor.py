"""Document text extraction from PDF and DOCX."""

from __future__ import annotations

import io
from pathlib import Path

from app.core.exceptions import FileValidationError
from app.core.logging import get_logger

logger = get_logger(__name__)


def extract_text_from_pdf(data: bytes) -> str:
    """Extract text from PDF bytes using PyMuPDF with pdfplumber fallback."""
    text_parts: list[str] = []

    try:
        import fitz

        with fitz.open(stream=data, filetype="pdf") as doc:
            for page in doc:
                page_text = page.get_text("text")
                if page_text:
                    text_parts.append(page_text)
        if any(part.strip() for part in text_parts):
            return "\n".join(text_parts)
    except Exception as exc:
        logger.warning("pymupdf_failed", error=str(exc))

    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text:
                    text_parts.append(page_text)
    except Exception as exc:
        logger.exception("pdfplumber_failed", error=str(exc))
        raise FileValidationError("Unable to extract text from PDF") from exc

    text = "\n".join(text_parts).strip()
    if not text:
        raise FileValidationError("PDF appears to be empty or image-only")
    return text


def extract_text_from_docx(data: bytes) -> str:
    """Extract text from DOCX bytes."""
    try:
        from docx import Document

        document = Document(io.BytesIO(data))
        paragraphs = [p.text for p in document.paragraphs if p.text and p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))
        text = "\n".join(paragraphs).strip()
        if not text:
            raise FileValidationError("DOCX appears to be empty")
        return text
    except FileValidationError:
        raise
    except Exception as exc:
        raise FileValidationError("Unable to extract text from DOCX") from exc


def extract_text(data: bytes, filename: str) -> str:
    """Dispatch extraction based on file extension."""
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext == "pdf":
        return extract_text_from_pdf(data)
    if ext == "docx":
        return extract_text_from_docx(data)
    raise FileValidationError(f"Unsupported file type: {ext}")

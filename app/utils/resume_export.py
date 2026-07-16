"""Export improved resume to PDF, DOCX, and plain text."""

from __future__ import annotations

import io
from typing import Literal


def improved_resume_to_text(text: str) -> bytes:
    return text.encode("utf-8")


def improved_resume_to_pdf(text: str, *, title: str = "Improved Resume") -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, leftMargin=54, rightMargin=54, topMargin=54, bottomMargin=54)
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        "ResumeBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        spaceAfter=6,
    )
    elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    for line in text.splitlines():
        safe = (
            line.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        if not safe.strip():
            elements.append(Spacer(1, 6))
            continue
        if safe.isupper() and len(safe) < 40:
            elements.append(Paragraph(f"<b>{safe}</b>", styles["Heading3"]))
        else:
            elements.append(Paragraph(safe, body))
    doc.build(elements)
    return buffer.getvalue()


def improved_resume_to_docx(text: str, *, title: str = "Improved Resume") -> bytes:
    from docx import Document

    document = Document()
    document.add_heading(title, level=0)
    for line in text.splitlines():
        if not line.strip():
            document.add_paragraph("")
            continue
        if line.isupper() and len(line) < 40:
            document.add_heading(line, level=2)
        else:
            document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def export_improved_resume(
    text: str,
    fmt: Literal["txt", "pdf", "docx"],
    *,
    title: str = "Improved Resume",
) -> tuple[bytes, str, str]:
    if fmt == "pdf":
        return improved_resume_to_pdf(text, title=title), "improved-resume.pdf", "application/pdf"
    if fmt == "docx":
        return (
            improved_resume_to_docx(text, title=title),
            "improved-resume.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    return improved_resume_to_text(text), "improved-resume.txt", "text/plain; charset=utf-8"

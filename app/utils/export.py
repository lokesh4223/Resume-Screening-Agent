"""Export helpers for CSV and PDF reports."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Sequence


def rankings_to_csv(rows: Sequence[dict[str, Any]]) -> bytes:
    buffer = io.StringIO()
    fieldnames = [
        "rank",
        "candidate_name",
        "candidate_email",
        "composite_score",
        "ats_score",
        "skill_match",
        "experience_score",
        "education_score",
        "certification_score",
        "project_score",
        "ai_confidence",
    ]
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def rankings_to_pdf(
    rows: Sequence[dict[str, Any]],
    *,
    job_title: str,
) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("AI Resume Screening — Ranking Report", styles["Title"]),
        Paragraph(f"Job: {job_title}", styles["Heading2"]),
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        ),
        Spacer(1, 16),
    ]

    data = [["Rank", "Candidate", "Email", "Composite", "ATS", "Skills"]]
    for row in rows:
        data.append([
            str(row.get("rank", "")),
            str(row.get("candidate_name", ""))[:40],
            str(row.get("candidate_email", "") or "")[:35],
            str(row.get("composite_score", "")),
            str(row.get("ats_score", "")),
            str(row.get("skill_match", "")),
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ])
    )
    elements.append(table)
    doc.build(elements)
    return buffer.getvalue()

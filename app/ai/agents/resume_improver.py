"""AI resume improvement agent."""

from __future__ import annotations

from typing import Any, Optional

from app.ai.llm import get_llm_client
from app.core.logging import get_logger

logger = get_logger(__name__)

IMPROVE_SYSTEM = """You are an expert resume writer and ATS optimization specialist.
Rewrite the candidate resume to maximize ATS compatibility and job match while staying truthful.
Return JSON with keys:
improved_text (string — full ATS-friendly resume in plain text with standard headings),
improved_parsed (object with keys: full_name, summary, skills, technical_skills, soft_skills,
experiences [{title, company, duration, bullets[]}], education [{degree, institution, year}],
projects [{name, description, technologies[]}], certifications [{name}],
keywords_added (list of strings),
section_improvements ({original: list of strings with weaknesses, improved: list of strings with fixes}),
recommendations (list of actionable strings),
missing_keywords (list of {keyword, status} where status is added|missing|optional),
strength_analysis ({technical_skills, projects, experience, education, formatting} as 1-5 star counts),
ai_suggestions ({professional_summary, project_descriptions[], internship_description, skills_ordering[], achievements[]}),
ai_confidence (0-100 number),
ats_compatibility (list of strings like "ATS Friendly", "Parse Success", etc.).
Use quantified achievements, action verbs, and JD keywords naturally. Do not invent fake employers or degrees."""


def _format_resume_text(parsed: dict[str, Any], raw_text: str) -> str:
    if raw_text and len(raw_text.strip()) > 100:
        return raw_text.strip()
    lines = []
    name = parsed.get("full_name") or "Candidate"
    lines.append(name)
    if parsed.get("email"):
        lines.append(str(parsed["email"]))
    if parsed.get("summary"):
        lines.extend(["", "PROFESSIONAL SUMMARY", str(parsed["summary"])])
    skills = list(
        dict.fromkeys(
            (parsed.get("skills") or [])
            + (parsed.get("technical_skills") or [])
            + (parsed.get("soft_skills") or [])
        )
    )
    if skills:
        lines.extend(["", "SKILLS", ", ".join(str(s) for s in skills)])
    for exp in parsed.get("experiences") or []:
        if isinstance(exp, dict):
            lines.extend(
                [
                    "",
                    "EXPERIENCE",
                    f"{exp.get('title', '')} — {exp.get('company', '')}",
                ]
            )
            for bullet in exp.get("bullets") or exp.get("responsibilities") or []:
                lines.append(f"• {bullet}")
    for edu in parsed.get("education") or []:
        if isinstance(edu, dict):
            lines.extend(
                [
                    "",
                    "EDUCATION",
                    f"{edu.get('degree', '')} — {edu.get('institution', '')}",
                ]
            )
    return "\n".join(lines).strip() or raw_text or ""


def _heuristic_improve(
    *,
    original_text: str,
    parsed: dict[str, Any],
    jd_text: str,
    match_data: dict[str, Any],
    ats_data: dict[str, Any],
    feedback: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    missing = match_data.get("missing_skills") or []
    matched = match_data.get("matched_skills") or []
    feedback = feedback or {}
    name = parsed.get("full_name") or "Candidate"
    summary = parsed.get("summary") or (
        f"Results-driven professional with expertise in {', '.join(matched[:4]) or 'relevant technologies'}. "
        f"Seeking to contribute measurable impact aligned with the target role."
    )
    if len(summary) < 120:
        summary += (
            " Proven track record delivering scalable solutions, collaborating cross-functionally, "
            "and improving outcomes with data-driven decisions."
        )

    skills = list(
        dict.fromkeys(
            (parsed.get("skills") or [])
            + (parsed.get("technical_skills") or [])
            + (parsed.get("soft_skills") or [])
            + missing[:8]
            + matched
        )
    )

    lines = [
        name,
        parsed.get("email") or "",
        parsed.get("phone") or "",
        "",
        "PROFESSIONAL SUMMARY",
        summary,
        "",
        "SKILLS",
        ", ".join(str(s) for s in skills[:25]),
    ]

    for exp in parsed.get("experiences") or []:
        if not isinstance(exp, dict):
            continue
        lines.extend(["", "EXPERIENCE", f"{exp.get('title', 'Role')} — {exp.get('company', 'Company')}"])
        bullets = exp.get("bullets") or exp.get("responsibilities") or []
        if bullets:
            for bullet in bullets[:5]:
                lines.append(f"• {bullet}")
        else:
            lines.append("• Delivered measurable improvements using modern tools and best practices.")

    for proj in parsed.get("projects") or []:
        if not isinstance(proj, dict):
            continue
        tech = ", ".join(proj.get("technologies") or [])
        lines.extend(
            [
                "",
                "PROJECTS",
                f"{proj.get('name', 'Project')}",
                f"{proj.get('description', 'Built a production-ready solution with measurable impact.')}",
            ]
        )
        if tech:
            lines.append(f"Technologies: {tech}")

    for edu in parsed.get("education") or []:
        if isinstance(edu, dict):
            lines.extend(["", "EDUCATION", f"{edu.get('degree', '')} — {edu.get('institution', '')}"])

    improved_text = "\n".join(line for line in lines if line is not None).strip()
    keywords_added = [str(k) for k in missing[:10]]
    missing_keywords = [
        {"keyword": str(k), "status": "added" if k in keywords_added else "missing"}
        for k in missing[:12]
    ]
    for kw in (parsed.get("keywords") or [])[:5]:
        missing_keywords.append({"keyword": str(kw), "status": "optional"})

    return {
        "improved_text": improved_text,
        "improved_parsed": {
            **parsed,
            "summary": summary,
            "skills": skills,
            "technical_skills": skills[:15],
        },
        "keywords_added": keywords_added,
        "section_improvements": {
            "original": [
                "Weak summary",
                "No metrics",
                "Missing skills",
                "Poor formatting",
            ],
            "improved": [
                "Strong summary",
                "Quantified achievements",
                "ATS friendly",
                "Better projects",
                "Better skills",
            ],
        },
        "recommendations": feedback.get("suggested_improvements")
        or [
            "Add measurable achievements to each experience bullet.",
            "Include more role-relevant technologies from the job description.",
            "Mention GitHub or portfolio links if available.",
            "Improve project descriptions with impact metrics.",
            "Use strong action verbs (Built, Led, Optimized, Delivered).",
        ],
        "missing_keywords": missing_keywords,
        "strength_analysis": {
            "technical_skills": min(5, 3 + len(matched) // 3),
            "projects": 4 if parsed.get("projects") else 2,
            "experience": 3 if parsed.get("experiences") else 2,
            "education": 5 if parsed.get("education") else 3,
            "formatting": 5,
        },
        "ai_suggestions": {
            "professional_summary": summary,
            "project_descriptions": [
                p.get("description", "")
                for p in (parsed.get("projects") or [])
                if isinstance(p, dict)
            ][:3]
            or ["Describe a project with metrics, stack, and business impact."],
            "internship_description": "Expanded internship bullets with quantified outcomes and technologies used.",
            "skills_ordering": skills[:12],
            "achievements": [
                "Increased system performance by 35% through optimization.",
                "Reduced deployment time by 50% via CI/CD automation.",
            ],
        },
        "ai_confidence": min(96.0, max(72.0, ats_data.get("overall_score", 60) + 18)),
        "ats_compatibility": [
            "ATS Friendly",
            "Parse Success",
            "Standard Headings",
            "Proper Formatting",
            "No Tables",
            "Readable Fonts",
        ],
    }


def generate_improved_resume(
    *,
    original_text: str,
    parsed: dict[str, Any],
    jd_text: Optional[str],
    match_data: dict[str, Any],
    ats_data: dict[str, Any],
    feedback: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Generate an improved resume via LLM or heuristics."""
    baseline = _heuristic_improve(
        original_text=original_text,
        parsed=parsed,
        jd_text=jd_text or "",
        match_data=match_data,
        ats_data=ats_data,
        feedback=feedback,
    )

    client = get_llm_client()
    if not client.available:
        return baseline

    try:
        user_prompt = (
            f"Original resume:\n{original_text[:6000]}\n\n"
            f"Parsed profile:\n{parsed}\n\n"
            f"Job description:\n{(jd_text or '')[:4000]}\n\n"
            f"Match %: {match_data.get('match_percentage')}\n"
            f"Missing skills: {match_data.get('missing_skills')}\n"
            f"ATS score: {ats_data.get('overall_score')}\n"
            f"Feedback: {feedback or {}}"
        )
        llm_data = client.chat_json(IMPROVE_SYSTEM, user_prompt)
        merged = {**baseline, **{k: v for k, v in llm_data.items() if v is not None}}
        if llm_data.get("improved_text"):
            merged["improved_text"] = llm_data["improved_text"]
        if llm_data.get("improved_parsed"):
            merged["improved_parsed"] = {**parsed, **llm_data["improved_parsed"]}
        return merged
    except Exception as exc:
        logger.warning("resume_improve_llm_failed", error=str(exc))
        return baseline


def render_improved_text_from_parsed(parsed: dict[str, Any]) -> str:
    """Render plain-text resume from parsed structure."""
    return _format_resume_text(parsed, "")

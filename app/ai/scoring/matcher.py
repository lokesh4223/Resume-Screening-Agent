"""Resume vs JD semantic matching."""

from __future__ import annotations

from typing import Any, Optional

from app.ai.embeddings import get_embedding_service
from app.ai.llm import get_llm_client
from app.core.logging import get_logger

logger = get_logger(__name__)


def _norm(items: Optional[list]) -> set[str]:
    if not items:
        return set()
    return {str(i).strip().lower() for i in items if str(i).strip()}


def compute_skill_overlap(
    resume_skills: list[str],
    required: list[str],
    preferred: list[str],
) -> dict[str, Any]:
    r = _norm(resume_skills)
    req = _norm(required)
    pref = _norm(preferred)
    jd_all = req | pref

    matched = sorted(r & jd_all)
    missing = sorted(req - r)
    additional = sorted(r - jd_all)

    if jd_all:
        match_pct = len(r & jd_all) / len(jd_all) * 100
    else:
        match_pct = 50.0

    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "additional_skills": additional,
        "skill_match_percentage": round(match_pct, 2),
    }


def hiring_recommendation(match_pct: float, missing_required: int) -> str:
    if match_pct >= 85 and missing_required <= 1:
        return "strong_hire"
    if match_pct >= 70 and missing_required <= 3:
        return "hire"
    if match_pct >= 55:
        return "maybe"
    if match_pct >= 40:
        return "lean_no"
    return "no_hire"


def derive_strengths_weaknesses(
    overlap: dict[str, Any],
    ats: dict[str, Any],
    candidate_years: Optional[float],
) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    weaknesses: list[str] = []

    if overlap["matched_skills"]:
        strengths.append(f"Strong skill overlap: {', '.join(overlap['matched_skills'][:8])}")
    if ats["experience_match_score"] >= 80:
        strengths.append("Experience level aligns well with the role.")
    if ats["project_match_score"] >= 75:
        strengths.append("Relevant project experience demonstrated.")
    if ats["certification_match_score"] >= 75:
        strengths.append("Certifications support role requirements.")
    if candidate_years and candidate_years >= 5:
        strengths.append(f"Solid tenure ({candidate_years} years).")

    if overlap["missing_skills"]:
        weaknesses.append(f"Missing required skills: {', '.join(overlap['missing_skills'][:8])}")
    if ats["experience_match_score"] < 60:
        weaknesses.append("Experience may not meet role expectations.")
    if ats["education_match_score"] < 60:
        weaknesses.append("Education may not meet stated requirements.")
    if ats["keyword_match_score"] < 50:
        weaknesses.append("Limited keyword alignment with the job description.")

    if not strengths:
        strengths.append("Candidate profile partially aligns with the role.")
    if not weaknesses:
        weaknesses.append("No major gaps detected relative to the job description.")

    return strengths, weaknesses


def match_resume_to_job(
    *,
    resume_text: str,
    jd_text: str,
    resume_skills: list[str],
    required_skills: list[str],
    preferred_skills: list[str],
    ats_result: dict[str, Any],
    candidate_years: Optional[float] = None,
) -> dict[str, Any]:
    """Full semantic + skill matching pipeline."""
    overlap = compute_skill_overlap(resume_skills, required_skills, preferred_skills)
    embedding_service = get_embedding_service()

    try:
        vectors = embedding_service.embed_texts([resume_text[:8000], jd_text[:8000]])
        semantic = embedding_service.cosine_similarity(vectors[0], vectors[1])
    except Exception as exc:
        logger.warning("embedding_similarity_failed", error=str(exc))
        semantic = overlap["skill_match_percentage"] / 100.0

    match_percentage = round(
        overlap["skill_match_percentage"] * 0.55 + semantic * 100 * 0.25 + ats_result["overall_score"] * 0.20,
        2,
    )
    match_percentage = min(max(match_percentage, 0.0), 100.0)

    strengths, weaknesses = derive_strengths_weaknesses(overlap, ats_result, candidate_years)
    recommendation = hiring_recommendation(match_percentage, len(overlap["missing_skills"]))

    # Optional LLM refinement of strengths/weaknesses
    llm = get_llm_client()
    ai_confidence = round(0.55 + semantic * 0.35 + (0.1 if llm.available else 0.0), 3)
    if llm.available:
        try:
            refined = llm.chat_json(
                "You are a recruiting analyst. Return JSON with keys strengths (list), weaknesses (list).",
                f"Resume excerpt:\n{resume_text[:3000]}\n\nJD excerpt:\n{jd_text[:3000]}\n\n"
                f"Matched: {overlap['matched_skills']}\nMissing: {overlap['missing_skills']}",
            )
            if refined.get("strengths"):
                strengths = refined["strengths"][:8]
            if refined.get("weaknesses"):
                weaknesses = refined["weaknesses"][:8]
            ai_confidence = min(ai_confidence + 0.1, 0.98)
        except Exception as exc:
            logger.warning("llm_match_refine_failed", error=str(exc))

    return {
        "match_percentage": match_percentage,
        "matched_skills": overlap["matched_skills"],
        "missing_skills": overlap["missing_skills"],
        "additional_skills": overlap["additional_skills"],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "hiring_recommendation": recommendation,
        "semantic_similarity": round(float(semantic), 4),
        "ai_confidence": ai_confidence,
        "analysis_details": {
            "skill_match_percentage": overlap["skill_match_percentage"],
            "ats_overall": ats_result["overall_score"],
        },
    }

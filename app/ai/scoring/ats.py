"""ATS scoring engine with explainable sub-scores."""

from __future__ import annotations

from typing import Any, Optional


WEIGHTS = {
    "skill": 0.30,
    "experience": 0.20,
    "education": 0.10,
    "keyword": 0.15,
    "project": 0.15,
    "certification": 0.10,
}


def _normalize_set(items: Optional[list]) -> set[str]:
    if not items:
        return set()
    return {str(i).strip().lower() for i in items if str(i).strip()}


def score_skills(
    resume_skills: set[str],
    required: set[str],
    preferred: set[str],
) -> tuple[float, dict[str, Any]]:
    if not required and not preferred:
        return 70.0, {"note": "No skills specified in JD; neutral score applied."}

    matched_required = resume_skills & required
    matched_preferred = resume_skills & preferred
    missing = required - resume_skills

    req_score = (len(matched_required) / len(required) * 100) if required else 80.0
    pref_score = (len(matched_preferred) / len(preferred) * 100) if preferred else 70.0
    score = req_score * 0.75 + pref_score * 0.25

    explanation = {
        "matched_required": sorted(matched_required),
        "matched_preferred": sorted(matched_preferred),
        "missing_required": sorted(missing),
        "formula": "0.75 * required_coverage + 0.25 * preferred_coverage",
        "required_coverage": round(req_score, 2),
        "preferred_coverage": round(pref_score, 2),
    }
    return round(min(score, 100.0), 2), explanation


def score_experience(
    candidate_years: Optional[float],
    min_years: Optional[float],
    max_years: Optional[float],
) -> tuple[float, dict[str, Any]]:
    if candidate_years is None:
        return 50.0, {"note": "Candidate experience years unknown; neutral score."}
    if min_years is None and max_years is None:
        return 70.0, {"note": "JD has no experience requirement; neutral-positive score."}

    target_min = min_years or 0
    target_max = max_years or (target_min + 5)

    if candidate_years < target_min:
        gap = target_min - candidate_years
        score = max(0.0, 100.0 - gap * 20)
        note = f"Candidate has {candidate_years}y; JD requires min {target_min}y."
    elif candidate_years > target_max:
        score = 90.0
        note = f"Candidate exceeds max range ({candidate_years}y > {target_max}y)."
    else:
        score = 100.0
        note = f"Candidate experience ({candidate_years}y) fits required range."

    return round(score, 2), {
        "candidate_years": candidate_years,
        "min_required": min_years,
        "max_required": max_years,
        "note": note,
    }


def score_education(
    education: list[dict[str, Any]],
    requirement: Optional[str],
) -> tuple[float, dict[str, Any]]:
    if not requirement:
        return 75.0, {"note": "No education requirement specified."}
    if not education:
        return 30.0, {"note": "No education found on resume."}

    req = requirement.lower()
    degrees = " ".join(
        f"{e.get('degree') or ''} {e.get('field_of_study') or ''} {e.get('institution') or ''}"
        for e in education
    ).lower()

    hierarchy = [
        ("phd", 100),
        ("master", 90),
        ("m.tech", 90),
        ("mba", 90),
        ("bachelor", 80),
        ("b.tech", 80),
        ("b.e", 80),
        ("associate", 60),
    ]
    required_level = 50
    for key, val in hierarchy:
        if key in req:
            required_level = val
            break

    candidate_level = 40
    for key, val in hierarchy:
        if key in degrees:
            candidate_level = max(candidate_level, val)

    if candidate_level >= required_level:
        score = 100.0
        note = "Education meets or exceeds requirement."
    else:
        score = max(20.0, 100.0 - (required_level - candidate_level))
        note = "Education below stated requirement."

    return round(score, 2), {
        "requirement": requirement,
        "candidate_level": candidate_level,
        "required_level": required_level,
        "note": note,
    }


def score_keywords(resume_text: str, keywords: list[str]) -> tuple[float, dict[str, Any]]:
    if not keywords:
        return 70.0, {"note": "No keywords extracted from JD."}
    lower = resume_text.lower()
    matched = [k for k in keywords if k.lower() in lower]
    score = len(matched) / len(keywords) * 100
    return round(score, 2), {
        "matched_keywords": matched[:30],
        "total_keywords": len(keywords),
        "match_ratio": round(len(matched) / len(keywords), 3),
    }


def score_projects(
    projects: list[dict[str, Any]],
    required_skills: set[str],
    technologies: list[str],
) -> tuple[float, dict[str, Any]]:
    if not projects:
        return 40.0, {"note": "No projects listed on resume."}

    tech_set = _normalize_set(technologies) | required_skills
    project_blob = " ".join(
        f"{p.get('name') or ''} {p.get('description') or ''} {' '.join(p.get('technologies') or [])}"
        for p in projects
    ).lower()
    matched = {t for t in tech_set if t in project_blob}
    coverage = (len(matched) / len(tech_set) * 100) if tech_set else 70.0
    volume_bonus = min(len(projects) * 5, 20)
    score = min(100.0, coverage * 0.8 + volume_bonus)
    return round(score, 2), {
        "project_count": len(projects),
        "matched_technologies": sorted(matched),
        "note": "Projects scored on tech relevance and volume.",
    }


def score_certifications(
    certifications: list[dict[str, Any]],
    required_certs: list[str],
) -> tuple[float, dict[str, Any]]:
    cert_names = _normalize_set([c.get("name") for c in certifications if c.get("name")])
    required = _normalize_set(required_certs)

    if not required:
        score = min(100.0, 60.0 + len(cert_names) * 8)
        return round(score, 2), {
            "candidate_certs": sorted(cert_names),
            "note": "No certifications required; scored on presence.",
        }

    matched = cert_names & required
    for req in required:
        for cert in cert_names:
            if req in cert or cert in req:
                matched.add(req)
    score = len(matched) / len(required) * 100 if required else 70.0
    return round(score, 2), {
        "matched": sorted(matched),
        "required": sorted(required),
        "candidate_certs": sorted(cert_names),
    }


def calculate_ats_scores(
    *,
    resume_text: str,
    resume_skills: list[str],
    candidate_years: Optional[float],
    education: list[dict[str, Any]],
    projects: list[dict[str, Any]],
    certifications: list[dict[str, Any]],
    jd_required_skills: list[str],
    jd_preferred_skills: list[str],
    jd_min_years: Optional[float],
    jd_max_years: Optional[float],
    jd_education: Optional[str],
    jd_keywords: list[str],
    jd_technologies: list[str],
    jd_certifications: list[str],
    semantic_similarity: Optional[float] = None,
) -> dict[str, Any]:
    """Compute full ATS scorecard with explanations."""
    r_skills = _normalize_set(resume_skills)
    required = _normalize_set(jd_required_skills)
    preferred = _normalize_set(jd_preferred_skills)

    skill_score, skill_exp = score_skills(r_skills, required, preferred)
    exp_score, exp_exp = score_experience(candidate_years, jd_min_years, jd_max_years)
    edu_score, edu_exp = score_education(education, jd_education)
    kw_score, kw_exp = score_keywords(resume_text, jd_keywords or [])
    proj_score, proj_exp = score_projects(projects, required, jd_technologies or [])
    cert_score, cert_exp = score_certifications(certifications, jd_certifications or [])

    overall = (
        skill_score * WEIGHTS["skill"]
        + exp_score * WEIGHTS["experience"]
        + edu_score * WEIGHTS["education"]
        + kw_score * WEIGHTS["keyword"]
        + proj_score * WEIGHTS["project"]
        + cert_score * WEIGHTS["certification"]
    )

    if semantic_similarity is not None:
        overall = overall * 0.9 + (semantic_similarity * 100) * 0.1

    overall = round(min(max(overall, 0.0), 100.0), 2)

    return {
        "overall_score": overall,
        "skill_match_score": skill_score,
        "experience_match_score": exp_score,
        "education_match_score": edu_score,
        "keyword_match_score": kw_score,
        "project_match_score": proj_score,
        "certification_match_score": cert_score,
        "score_explanations": {
            "overall": {
                "weights": WEIGHTS,
                "note": "Weighted sum of component scores; optional 10% semantic blend.",
                "semantic_similarity": semantic_similarity,
            },
            "skill": skill_exp,
            "experience": exp_exp,
            "education": edu_exp,
            "keyword": kw_exp,
            "project": proj_exp,
            "certification": cert_exp,
        },
    }

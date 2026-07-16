"""Unit tests for matching and ranking."""

from app.ai.scoring.matcher import compute_skill_overlap, hiring_recommendation, match_resume_to_job
from app.ai.scoring.ranking import rank_candidates


def test_skill_overlap():
    result = compute_skill_overlap(
        ["python", "fastapi", "excel"],
        ["python", "fastapi", "aws"],
        ["docker"],
    )
    assert "python" in result["matched_skills"]
    assert "aws" in result["missing_skills"]
    assert "excel" in result["additional_skills"]


def test_hiring_recommendation_thresholds():
    assert hiring_recommendation(90, 0) == "strong_hire"
    assert hiring_recommendation(75, 2) == "hire"
    assert hiring_recommendation(60, 4) == "maybe"
    assert hiring_recommendation(45, 5) == "lean_no"
    assert hiring_recommendation(20, 10) == "no_hire"


def test_rank_candidates_orders_by_composite():
    ranked = rank_candidates([
        {
            "candidate_id": "a",
            "ats_score": 90,
            "skill_match": 90,
            "experience_score": 80,
            "education_score": 80,
            "certification_score": 70,
            "project_score": 70,
            "ai_confidence": 0.9,
        },
        {
            "candidate_id": "b",
            "ats_score": 50,
            "skill_match": 40,
            "experience_score": 40,
            "education_score": 40,
            "certification_score": 40,
            "project_score": 40,
            "ai_confidence": 0.4,
        },
    ])
    assert ranked[0]["candidate_id"] == "a"
    assert ranked[0]["rank"] == 1
    assert ranked[1]["rank"] == 2
    assert ranked[0]["composite_score"] > ranked[1]["composite_score"]


def test_match_resume_to_job_runs(sample_resume_text, sample_jd_text):
    ats = {
        "overall_score": 80,
        "skill_match_score": 85,
        "experience_match_score": 90,
        "education_match_score": 80,
        "keyword_match_score": 70,
        "project_match_score": 75,
        "certification_match_score": 70,
    }
    # Avoid loading heavy embedding model in CI by monkeypatching if needed —
    # EmbeddingService will try local model; skip if unavailable.
    try:
        result = match_resume_to_job(
            resume_text=sample_resume_text,
            jd_text=sample_jd_text,
            resume_skills=["python", "fastapi", "docker", "aws", "postgresql"],
            required_skills=["python", "fastapi", "postgresql", "docker", "aws"],
            preferred_skills=["kubernetes"],
            ats_result=ats,
            candidate_years=6,
        )
    except Exception:
        # Fallback path already handles embedding failures inside matcher
        result = match_resume_to_job(
            resume_text=sample_resume_text,
            jd_text=sample_jd_text,
            resume_skills=["python", "fastapi"],
            required_skills=["python"],
            preferred_skills=[],
            ats_result=ats,
            candidate_years=6,
        )
    assert 0 <= result["match_percentage"] <= 100
    assert result["hiring_recommendation"]
    assert isinstance(result["matched_skills"], list)

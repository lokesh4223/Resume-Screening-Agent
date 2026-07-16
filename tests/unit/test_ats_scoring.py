"""Unit tests for ATS scoring."""

from app.ai.scoring.ats import calculate_ats_scores


def test_ats_perfect_skill_match():
    result = calculate_ats_scores(
        resume_text="python fastapi docker aws postgresql machine learning",
        resume_skills=["python", "fastapi", "docker", "aws", "postgresql"],
        candidate_years=6,
        education=[{"degree": "Bachelor of Science", "institution": "MIT"}],
        projects=[{"name": "API", "description": "FastAPI docker aws", "technologies": ["python"]}],
        certifications=[{"name": "AWS Certified"}],
        jd_required_skills=["python", "fastapi", "docker", "aws"],
        jd_preferred_skills=["postgresql"],
        jd_min_years=5,
        jd_max_years=10,
        jd_education="Bachelor",
        jd_keywords=["python", "fastapi", "docker", "aws", "api"],
        jd_technologies=["python", "fastapi"],
        jd_certifications=["aws"],
        semantic_similarity=0.9,
    )
    assert result["overall_score"] >= 70
    assert result["skill_match_score"] >= 75
    assert "skill" in result["score_explanations"]
    assert "weights" in result["score_explanations"]["overall"]


def test_ats_missing_skills_lowers_score():
    result = calculate_ats_scores(
        resume_text="excel powerpoint",
        resume_skills=["excel"],
        candidate_years=1,
        education=[],
        projects=[],
        certifications=[],
        jd_required_skills=["python", "fastapi", "kubernetes"],
        jd_preferred_skills=["aws"],
        jd_min_years=5,
        jd_max_years=8,
        jd_education="Master",
        jd_keywords=["python", "kubernetes"],
        jd_technologies=["python"],
        jd_certifications=["cka"],
    )
    assert result["overall_score"] < 50
    assert result["skill_match_score"] < 30

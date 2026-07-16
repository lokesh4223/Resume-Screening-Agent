"""Unit tests for resume and JD parsers."""

from app.ai.parsers.jd_parser import parse_job_description
from app.ai.parsers.resume_parser import parse_resume_heuristic


def test_resume_heuristic_extracts_contact(sample_resume_text):
    parsed = parse_resume_heuristic(sample_resume_text)
    assert parsed["email"] == "jane.doe@email.com"
    assert "python" in [s.lower() for s in parsed["skills"]]
    assert parsed["full_name"]
    assert parsed["total_experience_years"] is not None
    assert parsed["parser"] == "heuristic"


def test_jd_heuristic_extracts_requirements(sample_jd_text):
    parsed = parse_job_description(sample_jd_text, title="Senior Python Backend Engineer")
    assert parsed["title"] == "Senior Python Backend Engineer"
    assert parsed["min_experience_years"] == 5
    skills = [s.lower() for s in (parsed.get("required_skills") or [])]
    assert "python" in skills
    assert parsed.get("seniority_level") in {"senior", "lead", "manager", "mid", "junior", "intern", None}

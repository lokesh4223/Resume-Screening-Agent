"""Integration-style tests for feedback generation (no DB)."""

from app.ai.agents import generate_feedback


def test_generate_feedback_heuristic():
    fb = generate_feedback(
        resume_text="Python FastAPI engineer with Docker and AWS experience.",
        jd_text="Looking for Python FastAPI AWS Docker engineer.",
        candidate_name="Jane Doe",
        match_data={
            "match_percentage": 82,
            "matched_skills": ["python", "fastapi", "docker"],
            "missing_skills": ["kubernetes"],
            "strengths": ["Strong backend skills"],
            "weaknesses": ["Missing Kubernetes"],
            "hiring_recommendation": "hire",
        },
        ats_data={"overall_score": 78},
    )
    assert fb["resume_summary"]
    assert fb["hiring_recommendation"] == "hire"
    assert fb["interview_readiness"] in {"ready", "needs_prep", "not_ready"}
    assert isinstance(fb["suggested_courses"], list)
    assert fb["full_report"]["source"] in {"heuristic", "llm"}

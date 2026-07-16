"""AI feedback generation agent (LangGraph-compatible pipeline)."""

from __future__ import annotations

from typing import Any, Optional, TypedDict

from app.ai.llm import get_llm_client
from app.core.logging import get_logger

logger = get_logger(__name__)


class FeedbackState(TypedDict, total=False):
    resume_text: str
    jd_text: str
    candidate_name: str
    match_data: dict[str, Any]
    ats_data: dict[str, Any]
    result: dict[str, Any]


FEEDBACK_SYSTEM = """You are an expert technical recruiter and career coach.
Generate comprehensive candidate feedback as JSON with keys:
resume_summary (string),
candidate_summary (string),
strengths (list of strings),
weaknesses (list of strings),
missing_skills (list of strings),
suggested_improvements (list of strings),
suggested_certifications (list of strings),
suggested_courses (list of strings),
career_roadmap (list of strings — short actionable steps),
interview_readiness (one of: ready, needs_prep, not_ready),
hiring_recommendation (one of: strong_hire, hire, maybe, lean_no, no_hire).
Be specific, professional, and actionable."""


def _heuristic_feedback(
    *,
    candidate_name: str,
    match_data: dict[str, Any],
    ats_data: dict[str, Any],
) -> dict[str, Any]:
    missing = match_data.get("missing_skills") or []
    matched = match_data.get("matched_skills") or []
    strengths = match_data.get("strengths") or []
    weaknesses = match_data.get("weaknesses") or []
    recommendation = match_data.get("hiring_recommendation", "maybe")

    readiness = "ready"
    if ats_data.get("overall_score", 0) < 55:
        readiness = "not_ready"
    elif ats_data.get("overall_score", 0) < 70:
        readiness = "needs_prep"

    courses = [f"Course to strengthen: {s}" for s in missing[:5]]
    certs = [f"Consider certification related to: {s}" for s in missing[:3]]
    roadmap = [
        "Close critical skill gaps with focused practice projects.",
        "Update resume keywords to mirror the job description.",
        "Prepare STAR stories for top matched and missing skill areas.",
        "Complete 1–2 relevant certifications in the next quarter.",
    ]

    return {
        "resume_summary": (
            f"{candidate_name} shows an ATS score of {ats_data.get('overall_score', 0)} "
            f"with {len(matched)} matched skills against the target role."
        ),
        "candidate_summary": (
            f"Overall match {match_data.get('match_percentage', 0)}%. "
            f"Recommendation: {recommendation.replace('_', ' ')}."
        ),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_skills": missing,
        "suggested_improvements": [
            "Quantify impact with metrics in experience bullets.",
            "Add a skills section ordered by JD relevance.",
            "Highlight projects that demonstrate missing required skills.",
        ],
        "suggested_certifications": certs or ["Role-aligned professional certification"],
        "suggested_courses": courses or ["Advanced role fundamentals course"],
        "career_roadmap": roadmap,
        "interview_readiness": readiness,
        "hiring_recommendation": recommendation,
    }


def generate_feedback(
    *,
    resume_text: str,
    jd_text: Optional[str],
    candidate_name: str,
    match_data: dict[str, Any],
    ats_data: dict[str, Any],
) -> dict[str, Any]:
    """Generate recruiter feedback via LLM or heuristics."""
    baseline = _heuristic_feedback(
        candidate_name=candidate_name,
        match_data=match_data,
        ats_data=ats_data,
    )

    client = get_llm_client()
    if not client.available:
        baseline["full_report"] = {"source": "heuristic", **baseline}
        return baseline

    try:
        user_prompt = (
            f"Candidate: {candidate_name}\n"
            f"ATS overall: {ats_data.get('overall_score')}\n"
            f"Match %: {match_data.get('match_percentage')}\n"
            f"Matched skills: {match_data.get('matched_skills')}\n"
            f"Missing skills: {match_data.get('missing_skills')}\n\n"
            f"Resume:\n{resume_text[:5000]}\n\n"
            f"Job Description:\n{(jd_text or '')[:4000]}"
        )
        llm_data = client.chat_json(FEEDBACK_SYSTEM, user_prompt)
        merged = {**baseline, **{k: v for k, v in llm_data.items() if v}}
        merged["full_report"] = {"source": "llm", **merged}
        return merged
    except Exception as exc:
        logger.warning("feedback_llm_failed", error=str(exc))
        baseline["full_report"] = {"source": "heuristic", **baseline}
        return baseline


def run_feedback_graph(state: FeedbackState) -> FeedbackState:
    """LangGraph-style node: generate feedback and attach to state.

    Can be composed into a larger LangGraph StateGraph when needed.
    """
    result = generate_feedback(
        resume_text=state.get("resume_text", ""),
        jd_text=state.get("jd_text"),
        candidate_name=state.get("candidate_name", "Candidate"),
        match_data=state.get("match_data", {}),
        ats_data=state.get("ats_data", {}),
    )
    state["result"] = result
    return state


def build_screening_graph():
    """Build a LangGraph StateGraph for the screening pipeline when langgraph is available."""
    try:
        from langgraph.graph import END, StateGraph

        graph = StateGraph(FeedbackState)
        graph.add_node("generate_feedback", run_feedback_graph)
        graph.set_entry_point("generate_feedback")
        graph.add_edge("generate_feedback", END)
        return graph.compile()
    except Exception as exc:
        logger.warning("langgraph_unavailable", error=str(exc))
        return None

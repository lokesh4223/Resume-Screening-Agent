"""Ranking engine for large candidate pools."""

from __future__ import annotations

from typing import Any


RANK_WEIGHTS = {
    "ats_score": 0.30,
    "skill_match": 0.25,
    "experience_score": 0.15,
    "education_score": 0.10,
    "certification_score": 0.08,
    "project_score": 0.07,
    "ai_confidence": 0.05,
}


def compute_composite_score(components: dict[str, float]) -> float:
    total = 0.0
    for key, weight in RANK_WEIGHTS.items():
        total += float(components.get(key, 0.0)) * weight
    return round(min(max(total, 0.0), 100.0), 2)


def rank_candidates(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Rank candidates by composite score.

    Each entry must include component scores and candidate_id.
    Returns entries with rank and composite_score populated, sorted by rank.
    """
    ranked: list[dict[str, Any]] = []
    for entry in entries:
        components = {
            "ats_score": entry.get("ats_score", 0.0),
            "skill_match": entry.get("skill_match", 0.0),
            "experience_score": entry.get("experience_score", 0.0),
            "education_score": entry.get("education_score", 0.0),
            "certification_score": entry.get("certification_score", 0.0),
            "project_score": entry.get("project_score", 0.0),
            "ai_confidence": float(entry.get("ai_confidence", 0.5)) * 100,
        }
        composite = compute_composite_score(components)
        ranked.append({
            **entry,
            "composite_score": composite,
            "score_breakdown": {**components, "weights": RANK_WEIGHTS},
        })

    ranked.sort(key=lambda x: x["composite_score"], reverse=True)
    for i, item in enumerate(ranked, start=1):
        item["rank"] = i
    return ranked

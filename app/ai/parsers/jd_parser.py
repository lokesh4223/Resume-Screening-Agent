"""Job description analysis and structured extraction."""

from __future__ import annotations

import re
from typing import Any, Optional

from app.ai.llm import get_llm_client
from app.ai.parsers.resume_parser import SOFT_SKILLS, TECHNICAL_SKILLS
from app.core.logging import get_logger

logger = get_logger(__name__)

SENIORITY_PATTERNS = [
    (r"\bintern\b|\binternship\b", "intern"),
    (r"\bjunior\b|\bentry[\s-]?level\b|\bassociate\b", "junior"),
    (r"\bmid[\s-]?level\b|\bintermediate\b", "mid"),
    (r"\bsenior\b|\bsr\.?\b", "senior"),
    (r"\bstaff\b|\bprincipal\b|\blead\b", "lead"),
    (r"\bmanager\b|\bdirector\b|\bvp\b|\bhead of\b", "manager"),
]

INDUSTRY_KEYWORDS = {
    "fintech": ["fintech", "banking", "finance", "payments"],
    "healthcare": ["healthcare", "healthtech", "medical", "pharma"],
    "ecommerce": ["ecommerce", "e-commerce", "retail"],
    "saas": ["saas", "b2b software", "cloud software"],
    "ai": ["artificial intelligence", "machine learning", "ai/ml", "llm"],
    "cybersecurity": ["cybersecurity", "security", "infosec"],
}


def _extract_years(text: str) -> tuple[Optional[float], Optional[float]]:
    patterns = [
        r"(\d+)\+?\s*(?:-|to)\s*(\d+)\+?\s*years?",
        r"(\d+)\+\s*years?",
        r"minimum\s+of\s+(\d+)\s*years?",
        r"at\s+least\s+(\d+)\s*years?",
        r"(\d+)\s*years?\s+(?:of\s+)?experience",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            groups = match.groups()
            if len(groups) == 2:
                return float(groups[0]), float(groups[1])
            return float(groups[0]), None
    return None, None


def _detect_seniority(text: str) -> Optional[str]:
    lower = text.lower()
    for pattern, level in SENIORITY_PATTERNS:
        if re.search(pattern, lower):
            return level
    return None


def _detect_industry(text: str) -> Optional[str]:
    lower = text.lower()
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        if any(k in lower for k in keywords):
            return industry
    return None


def _extract_skill_lists(text: str) -> tuple[list[str], list[str]]:
    lower = text.lower()
    found = sorted({s for s in TECHNICAL_SKILLS if s in lower})
    # Split roughly: skills mentioned near "required" vs "preferred/nice"
    preferred_section = re.search(
        r"(?:preferred|nice\s+to\s+have|bonus|plus)([\s\S]{0,800})",
        lower,
    )
    preferred: list[str] = []
    if preferred_section:
        chunk = preferred_section.group(1)
        preferred = sorted({s for s in found if s in chunk})
    required = [s for s in found if s not in preferred]
    soft = sorted({s for s in SOFT_SKILLS if s in lower})
    return required + soft[:5], preferred


def _extract_keywords(text: str) -> list[str]:
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9+.#-]{1,30}\b", text)
    stop = {
        "the", "and", "for", "with", "you", "our", "will", "are", "this", "that",
        "from", "have", "been", "your", "job", "role", "team", "work", "ability",
    }
    freq: dict[str, int] = {}
    for w in words:
        lw = w.lower()
        if lw in stop or len(lw) < 3:
            continue
        freq[lw] = freq.get(lw, 0) + 1
    ranked = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    return [w for w, _ in ranked[:40]]


def _extract_education(text: str) -> Optional[str]:
    match = re.search(
        r"(bachelor|master|phd|b\.?tech|m\.?tech|mba|degree)[^\n.]{0,80}",
        text,
        re.I,
    )
    return match.group(0).strip() if match else None


def _extract_responsibilities(text: str) -> Optional[str]:
    match = re.search(
        r"(?:responsibilities|what\s+you.?ll\s+do|key\s+duties)([\s\S]{50,1500})",
        text,
        re.I,
    )
    if match:
        return match.group(0).strip()[:2000]
    return None


JD_LLM_SYSTEM = """You are an expert talent acquisition analyst.
Extract structured requirements from the job description.
Return JSON with keys:
title, company, required_skills (list), preferred_skills (list),
min_experience_years (float|null), max_experience_years (float|null),
education_requirement, responsibilities, keywords (list),
certifications (list), technologies (list), tools (list),
industry, seniority_level (intern|junior|mid|senior|lead|manager)."""


def parse_job_description_heuristic(text: str, title: Optional[str] = None) -> dict[str, Any]:
    """Rule-based JD parsing."""
    required, preferred = _extract_skill_lists(text)
    min_exp, max_exp = _extract_years(text)
    return {
        "title": title,
        "required_skills": required,
        "preferred_skills": preferred,
        "min_experience_years": min_exp,
        "max_experience_years": max_exp,
        "education_requirement": _extract_education(text),
        "responsibilities": _extract_responsibilities(text),
        "keywords": _extract_keywords(text),
        "certifications": [],
        "technologies": [s for s in required if s in TECHNICAL_SKILLS],
        "tools": [],
        "industry": _detect_industry(text),
        "seniority_level": _detect_seniority(text),
        "parser": "heuristic",
    }


def parse_job_description_with_llm(text: str) -> Optional[dict[str, Any]]:
    client = get_llm_client()
    if not client.available:
        return None
    try:
        data = client.chat_json(JD_LLM_SYSTEM, text[:10000])
        data["parser"] = "llm"
        return data
    except Exception as exc:
        logger.warning("llm_jd_parse_failed", error=str(exc))
        return None


def parse_job_description(text: str, title: Optional[str] = None) -> dict[str, Any]:
    """Parse JD with LLM preference and heuristic fallback."""
    heuristic = parse_job_description_heuristic(text, title=title)
    llm_result = parse_job_description_with_llm(text)
    if not llm_result:
        return heuristic
    merged = {**heuristic, **{k: v for k, v in llm_result.items() if v not in (None, "", [], {})}}
    if title:
        merged["title"] = title
    merged["parser"] = "hybrid"
    return merged

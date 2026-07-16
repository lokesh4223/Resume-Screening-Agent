"""Structured resume parsing using spaCy + LLM + heuristics."""

from __future__ import annotations

import re
from typing import Any, Optional

from app.ai.llm import get_llm_client
from app.core.logging import get_logger

logger = get_logger(__name__)

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}"
)
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-/%]+", re.I)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+", re.I)
URL_RE = re.compile(r"https?://[^\s)]+", re.I)

TECHNICAL_SKILLS = {
    "python", "java", "javascript", "typescript", "go", "golang", "rust", "c++", "c#",
    "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "sql", "nosql",
    "react", "angular", "vue", "next.js", "node.js", "express", "django", "flask",
    "fastapi", "spring", "spring boot", ".net", "laravel", "rails",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
    "jenkins", "github actions", "gitlab ci", "ci/cd",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "cassandra",
    "kafka", "rabbitmq", "spark", "hadoop", "airflow",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "keras",
    "nlp", "computer vision", "machine learning", "deep learning", "llm",
    "langchain", "openai", "huggingface", "faiss",
    "html", "css", "tailwind", "bootstrap", "graphql", "rest", "grpc",
    "linux", "bash", "git", "jira", "agile", "scrum",
}

SOFT_SKILLS = {
    "leadership", "communication", "teamwork", "problem solving", "critical thinking",
    "time management", "adaptability", "creativity", "collaboration", "mentoring",
    "presentation", "negotiation", "analytical", "detail oriented",
}

DEGREE_KEYWORDS = ["bachelor", "master", "phd", "b.tech", "m.tech", "b.sc", "m.sc", "mba", "b.e", "m.e"]


def _extract_contact(text: str) -> dict[str, Any]:
    emails = EMAIL_RE.findall(text)
    phones = PHONE_RE.findall(text)
    linkedin = LINKEDIN_RE.findall(text)
    github = GITHUB_RE.findall(text)
    urls = [u for u in URL_RE.findall(text) if "linkedin" not in u.lower() and "github" not in u.lower()]

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    full_name = lines[0][:120] if lines else "Unknown Candidate"
    # Prefer first non-email/URL line for name
    for line in lines[:5]:
        if "@" not in line and not line.lower().startswith("http") and len(line.split()) <= 6:
            full_name = line[:120]
            break

    return {
        "full_name": full_name,
        "email": emails[0].lower() if emails else None,
        "phone": phones[0] if phones else None,
        "linkedin_url": linkedin[0] if linkedin else None,
        "github_url": github[0] if github else None,
        "portfolio_url": urls[0] if urls else None,
        "address": None,
    }


def _extract_skills(text: str) -> dict[str, list[str]]:
    lower = text.lower()
    technical = sorted({s for s in TECHNICAL_SKILLS if s in lower})
    soft = sorted({s for s in SOFT_SKILLS if s in lower})
    return {"technical_skills": technical, "soft_skills": soft, "skills": technical + soft}


def _extract_sections(text: str) -> dict[str, str]:
    section_headers = {
        "experience": r"(?:work\s+)?experience|employment|professional\s+experience",
        "education": r"education|academic",
        "skills": r"skills|technical\s+skills|technologies",
        "projects": r"projects|personal\s+projects",
        "certifications": r"certifications?|licenses?",
        "achievements": r"achievements|awards|honors",
        "publications": r"publications|research",
        "languages": r"languages",
        "summary": r"summary|profile|objective|about\s+me",
    }
    sections: dict[str, str] = {}
    lower = text.lower()
    positions: list[tuple[int, str]] = []
    for name, pattern in section_headers.items():
        match = re.search(rf"(?m)^\s*(?:{pattern})\s*:?\s*$", lower, re.I)
        if match:
            positions.append((match.start(), name))
    positions.sort()
    for i, (start, name) in enumerate(positions):
        end = positions[i + 1][0] if i + 1 < len(positions) else len(text)
        sections[name] = text[start:end].strip()
    return sections


def _parse_experience(section: str) -> list[dict[str, Any]]:
    experiences: list[dict[str, Any]] = []
    chunks = re.split(r"\n{2,}", section)
    for chunk in chunks[1:6]:
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
        if len(lines) < 1:
            continue
        is_internship = "intern" in chunk.lower()
        experiences.append({
            "company_name": lines[1] if len(lines) > 1 else lines[0],
            "job_title": lines[0],
            "location": None,
            "start_date": None,
            "end_date": None,
            "is_current": "present" in chunk.lower() or "current" in chunk.lower(),
            "is_internship": is_internship,
            "description": "\n".join(lines[2:]) if len(lines) > 2 else chunk,
            "achievements": None,
        })
    return experiences


def _parse_education(section: str) -> list[dict[str, Any]]:
    education: list[dict[str, Any]] = []
    chunks = re.split(r"\n{2,}", section)
    cgpa_re = re.compile(r"(?:cgpa|gpa)\s*[:=]?\s*(\d+(?:\.\d+)?)", re.I)
    for chunk in chunks[1:5]:
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
        if not lines:
            continue
        degree = None
        for line in lines:
            if any(k in line.lower() for k in DEGREE_KEYWORDS):
                degree = line
                break
        cgpa_match = cgpa_re.search(chunk)
        education.append({
            "institution": lines[0],
            "degree": degree,
            "field_of_study": None,
            "start_date": None,
            "end_date": None,
            "cgpa": float(cgpa_match.group(1)) if cgpa_match else None,
            "description": chunk,
        })
    return education


def _parse_projects(section: str) -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    chunks = re.split(r"\n{2,}", section)
    for chunk in chunks[1:8]:
        lines = [ln.strip() for ln in chunk.splitlines() if ln.strip()]
        if not lines:
            continue
        projects.append({
            "name": lines[0][:255],
            "description": "\n".join(lines[1:]) if len(lines) > 1 else None,
            "technologies": [],
            "url": None,
            "achievements": None,
        })
    return projects


def _parse_certifications(section: str) -> list[dict[str, Any]]:
    certs: list[dict[str, Any]] = []
    for line in section.splitlines()[1:]:
        line = line.strip(" -•\t")
        if len(line) < 3:
            continue
        certs.append({
            "name": line[:255],
            "issuing_organization": None,
            "issue_date": None,
            "expiry_date": None,
            "credential_id": None,
            "credential_url": None,
        })
    return certs[:15]


def _estimate_experience_years(experiences: list[dict[str, Any]], text: str) -> Optional[float]:
    years_match = re.search(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience", text, re.I)
    if years_match:
        return float(years_match.group(1))
    return float(max(len(experiences) * 1.5, 0))


def parse_resume_heuristic(text: str) -> dict[str, Any]:
    """Rule-based resume parser — always available without LLM."""
    contact = _extract_contact(text)
    skills = _extract_skills(text)
    sections = _extract_sections(text)

    experiences = _parse_experience(sections.get("experience", ""))
    education = _parse_education(sections.get("education", ""))
    projects = _parse_projects(sections.get("projects", ""))
    certifications = _parse_certifications(sections.get("certifications", ""))

    languages = None
    if "languages" in sections:
        languages = sections["languages"].split("\n", 1)[-1].strip()[:500]

    summary = sections.get("summary", "")
    if summary:
        summary = "\n".join(summary.splitlines()[1:])[:2000]

    current_title = experiences[0]["job_title"] if experiences else None

    return {
        **contact,
        **skills,
        "summary": summary or None,
        "experience": experiences,
        "internship_experience": [e for e in experiences if e.get("is_internship")],
        "education": education,
        "projects": projects,
        "certifications": certifications,
        "achievements": sections.get("achievements"),
        "publications": sections.get("publications"),
        "languages": languages,
        "total_experience_years": _estimate_experience_years(experiences, text),
        "current_title": current_title,
        "company_names": [e["company_name"] for e in experiences],
        "job_titles": [e["job_title"] for e in experiences],
        "parser": "heuristic",
    }


RESUME_LLM_SYSTEM = """You are an expert resume parser for ATS systems.
Extract structured candidate information from the resume text.
Return valid JSON with these keys:
full_name, email, phone, address, linkedin_url, github_url, portfolio_url,
summary, skills (list), technical_skills (list), soft_skills (list),
experience (list of {company_name, job_title, location, start_date, end_date, is_current, is_internship, description, achievements}),
education (list of {institution, degree, field_of_study, start_date, end_date, cgpa, description}),
certifications (list of {name, issuing_organization, issue_date, expiry_date}),
projects (list of {name, description, technologies, url, achievements}),
achievements (string or list), publications (string or list), languages (string),
total_experience_years (float), current_title (string).
Use null for missing fields. Dates as YYYY-MM-DD strings when possible."""


def parse_resume_with_llm(text: str) -> Optional[dict[str, Any]]:
    """LLM-enhanced resume parsing when OpenAI is available."""
    client = get_llm_client()
    if not client.available:
        return None
    try:
        truncated = text[:12000]
        data = client.chat_json(RESUME_LLM_SYSTEM, truncated)
        data["parser"] = "llm"
        return data
    except Exception as exc:
        logger.warning("llm_resume_parse_failed", error=str(exc))
        return None


def parse_resume(text: str) -> dict[str, Any]:
    """Parse resume text into structured data. Prefers LLM, falls back to heuristics."""
    llm_result = parse_resume_with_llm(text)
    heuristic = parse_resume_heuristic(text)
    if not llm_result:
        return heuristic

    # Merge: LLM primary, fill gaps from heuristic
    merged = {**heuristic, **{k: v for k, v in llm_result.items() if v not in (None, "", [], {})}}
    if not merged.get("skills") and heuristic.get("skills"):
        merged["skills"] = heuristic["skills"]
        merged["technical_skills"] = heuristic.get("technical_skills", [])
        merged["soft_skills"] = heuristic.get("soft_skills", [])
    merged["parser"] = "hybrid" if llm_result else "heuristic"
    return merged

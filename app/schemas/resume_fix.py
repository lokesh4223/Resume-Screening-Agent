"""Resume fix / improvement schemas."""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class FixResumeRequest(BaseModel):
    job_description_id: UUID


class OptimizeResumeRequest(BaseModel):
    resume_id: UUID
    job_description_id: UUID


class KeywordStatus(BaseModel):
    keyword: str
    status: str = Field(description="added | missing | optional")


class StrengthAnalysis(BaseModel):
    technical_skills: int = Field(ge=1, le=5)
    projects: int = Field(ge=1, le=5)
    experience: int = Field(ge=1, le=5)
    education: int = Field(ge=1, le=5)
    formatting: int = Field(ge=1, le=5)


class JobMatchBreakdown(BaseModel):
    overall: float
    skills: float
    experience: float
    education: float
    projects: float


class ResumeComparisonData(BaseModel):
    ats_score: dict[str, float]
    keywords_added: list[str]
    section_improvements: dict[str, list[str]]
    ai_confidence: float
    ai_confidence_message: str
    job_match: JobMatchBreakdown
    ats_compatibility: list[str]
    recommendations: list[str]
    missing_keywords: list[KeywordStatus]
    strength_analysis: StrengthAnalysis
    ai_suggestions: dict[str, Any]


class ResumeRevisionResponse(ORMModel):
    id: UUID
    resume_id: UUID
    job_description_id: Optional[UUID] = None
    version_number: int
    original_text: str
    improved_text: str
    original_ats_score: float
    improved_ats_score: float
    ai_confidence: float
    job_match_score: float
    recommendations: Optional[list[str]] = None
    missing_keywords: Optional[list[dict[str, str]]] = None
    comparison_data: Optional[dict[str, Any]] = None
    is_default: bool
    created_at: datetime


class FixResumeResponse(BaseModel):
    revision: ResumeRevisionResponse
    comparison: ResumeComparisonData


class ResumeRevisionListItem(ORMModel):
    id: UUID
    resume_id: UUID
    version_number: int
    original_ats_score: float
    improved_ats_score: float
    ai_confidence: float
    job_match_score: float
    is_default: bool
    created_at: datetime

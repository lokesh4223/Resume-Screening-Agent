"""Analysis, ATS, ranking, feedback, and report schemas."""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class AnalyzeRequest(BaseModel):
    resume_id: UUID
    job_description_id: UUID
    generate_feedback: bool = True


class BulkAnalyzeRequest(BaseModel):
    job_description_id: UUID
    resume_ids: Optional[List[UUID]] = None
    generate_feedback: bool = False


class MatchAnalysisResponse(ORMModel):
    id: UUID
    resume_id: UUID
    job_description_id: UUID
    match_percentage: float
    matched_skills: Optional[List[str]] = None
    missing_skills: Optional[List[str]] = None
    additional_skills: Optional[List[str]] = None
    strengths: Optional[List[str]] = None
    weaknesses: Optional[List[str]] = None
    hiring_recommendation: str
    semantic_similarity: Optional[float] = None
    ai_confidence: Optional[float] = None
    analysis_details: Optional[dict[str, Any]] = None
    status: str
    created_at: datetime


class ATSReportResponse(ORMModel):
    id: UUID
    resume_id: UUID
    job_description_id: UUID
    overall_score: float
    skill_match_score: float
    experience_match_score: float
    education_match_score: float
    keyword_match_score: float
    project_match_score: float
    certification_match_score: float
    score_explanations: dict[str, Any]
    details: Optional[dict[str, Any]] = None
    created_at: datetime


class RankingItemResponse(ORMModel):
    id: UUID
    candidate_id: UUID
    job_description_id: UUID
    rank: int
    composite_score: float
    ats_score: float
    skill_match: float
    experience_score: float
    education_score: float
    certification_score: float
    project_score: float
    ai_confidence: float
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    score_breakdown: Optional[dict[str, Any]] = None


class RankRequest(BaseModel):
    job_description_id: UUID
    limit: int = Field(default=100, ge=1, le=5000)


class FeedbackResponse(ORMModel):
    id: UUID
    candidate_id: UUID
    job_description_id: Optional[UUID] = None
    resume_summary: Optional[str] = None
    candidate_summary: Optional[str] = None
    strengths: Optional[List[str]] = None
    weaknesses: Optional[List[str]] = None
    missing_skills: Optional[List[str]] = None
    suggested_improvements: Optional[List[str]] = None
    suggested_certifications: Optional[List[str]] = None
    suggested_courses: Optional[List[str]] = None
    career_roadmap: Optional[List[str]] = None
    interview_readiness: Optional[str] = None
    hiring_recommendation: Optional[str] = None
    full_report: Optional[dict[str, Any]] = None
    created_at: datetime


class FeedbackRequest(BaseModel):
    candidate_id: UUID
    job_description_id: Optional[UUID] = None
    resume_id: Optional[UUID] = None


class AnalyticsResponse(BaseModel):
    total_candidates: int
    total_resumes: int
    total_jobs: int
    total_analyses: int
    average_ats_score: float
    top_skills: List[dict[str, Any]]
    hiring_recommendations: dict[str, int]
    resumes_by_status: dict[str, int]


class ExportRequest(BaseModel):
    job_description_id: UUID
    format: str = Field(default="csv", pattern="^(csv|pdf)$")
    include_feedback: bool = False


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: Optional[Any] = None

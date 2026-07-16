"""Analysis, ATS, ranking, and feedback models."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.resume import Resume
    from app.db.models.job_description import JobDescription
    from app.db.models.candidate import Candidate


class ResumeAnalysis(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Semantic match analysis between a resume and a job description."""

    __tablename__ = "resume_analyses"
    __table_args__ = (
        UniqueConstraint("resume_id", "job_description_id", name="uq_resume_jd_analysis"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    match_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    matched_skills: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    missing_skills: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    additional_skills: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    strengths: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    weaknesses: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    hiring_recommendation: Mapped[str] = mapped_column(String(100), nullable=False)
    semantic_similarity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ai_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    analysis_details: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="completed", nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="analyses")
    job_description: Mapped["JobDescription"] = relationship(back_populates="analyses")


class ATSReport(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Detailed ATS scoring breakdown with explanations."""

    __tablename__ = "ats_reports"
    __table_args__ = (
        UniqueConstraint("resume_id", "job_description_id", name="uq_resume_jd_ats"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    education_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    keyword_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    project_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    certification_match_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_explanations: Mapped[dict] = mapped_column(JSONB, nullable=False)
    details: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    resume: Mapped["Resume"] = relationship(back_populates="ats_reports")
    job_description: Mapped["JobDescription"] = relationship(back_populates="ats_reports")


class CandidateRanking(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Ranked candidate for a given job description."""

    __tablename__ = "candidate_rankings"
    __table_args__ = (
        UniqueConstraint("candidate_id", "job_description_id", name="uq_candidate_jd_ranking"),
    )

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    ats_score: Mapped[float] = mapped_column(Float, nullable=False)
    skill_match: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)
    education_score: Mapped[float] = mapped_column(Float, nullable=False)
    certification_score: Mapped[float] = mapped_column(Float, nullable=False)
    project_score: Mapped[float] = mapped_column(Float, nullable=False)
    ai_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    score_breakdown: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    candidate: Mapped["Candidate"] = relationship(back_populates="rankings")
    job_description: Mapped["JobDescription"] = relationship(back_populates="rankings")


class RecruiterFeedback(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """AI-generated recruiter feedback for a candidate/job pair."""

    __tablename__ = "recruiter_feedback"

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resume_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    candidate_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    strengths: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    weaknesses: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    missing_skills: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    suggested_improvements: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    suggested_certifications: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    suggested_courses: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    career_roadmap: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    interview_readiness: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    hiring_recommendation: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    full_report: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    candidate: Mapped["Candidate"] = relationship(back_populates="feedback")
    job_description: Mapped[Optional["JobDescription"]] = relationship(back_populates="feedback")

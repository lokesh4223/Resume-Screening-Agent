"""Job description model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.user import User
    from app.db.models.skill import JobSkill
    from app.db.models.analysis import ResumeAnalysis, ATSReport, CandidateRanking, RecruiterFeedback
    from app.db.models.resume_revision import ResumeRevision


class JobDescription(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Job posting / description analyzed for matching."""

    __tablename__ = "job_descriptions"

    recruiter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    employment_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    seniority_level: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    min_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    education_requirement: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    responsibilities: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    required_skills: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    preferred_skills: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    keywords: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    certifications: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    technologies: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    tools: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    openings: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    recruiter: Mapped["User"] = relationship(back_populates="job_descriptions")
    skills: Mapped[list["JobSkill"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )
    analyses: Mapped[list["ResumeAnalysis"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )
    ats_reports: Mapped[list["ATSReport"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )
    rankings: Mapped[list["CandidateRanking"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )
    feedback: Mapped[list["RecruiterFeedback"]] = relationship(
        back_populates="job_description", cascade="all, delete-orphan"
    )
    revisions: Mapped[list["ResumeRevision"]] = relationship(back_populates="job_description")

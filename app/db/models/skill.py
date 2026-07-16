"""Skill catalog and association tables."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.resume import Resume
    from app.db.models.job_description import JobDescription


class Skill(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Canonical skill vocabulary."""

    __tablename__ = "skills"
    __table_args__ = (UniqueConstraint("name_normalized", name="uq_skill_name_normalized"),)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    name_normalized: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), default="technical", nullable=False)

    resume_skills: Mapped[list["ResumeSkill"]] = relationship(back_populates="skill")
    job_skills: Mapped[list["JobSkill"]] = relationship(back_populates="skill")


class ResumeSkill(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Many-to-many: resume ↔ skill."""

    __tablename__ = "resume_skills"
    __table_args__ = (
        UniqueConstraint("resume_id", "skill_id", name="uq_resume_skill"),
    )

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    proficiency: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    years_experience: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_technical: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="parsed", nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="resume_skills")


class JobSkill(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Many-to-many: job description ↔ skill."""

    __tablename__ = "job_skills"
    __table_args__ = (
        UniqueConstraint("job_description_id", "skill_id", name="uq_job_skill"),
    )

    job_description_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    job_description: Mapped["JobDescription"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="job_skills")

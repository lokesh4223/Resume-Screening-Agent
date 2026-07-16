"""Improved resume revision model."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, Float, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.db.models.job_description import JobDescription
    from app.db.models.resume import Resume
    from app.db.models.user import User


class ResumeRevision(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """AI-improved resume version with comparison metadata."""

    __tablename__ = "resume_revisions"

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_description_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    improved_text: Mapped[str] = mapped_column(Text, nullable=False)
    improved_parsed_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    original_ats_score: Mapped[float] = mapped_column(Float, nullable=False)
    improved_ats_score: Mapped[float] = mapped_column(Float, nullable=False)
    ai_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    job_match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    recommendations: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    missing_keywords: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    comparison_data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="revisions")
    job_description: Mapped[Optional["JobDescription"]] = relationship(back_populates="revisions")
    user: Mapped["User"] = relationship(back_populates="resume_revisions")

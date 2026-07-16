"""Candidate repository with search/filter support."""

from typing import Optional, Sequence, Tuple
from uuid import UUID

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.candidate import Candidate
from app.db.models.resume import Resume
from app.db.models.skill import ResumeSkill, Skill
from app.repositories.base import BaseRepository


class CandidateRepository(BaseRepository[Candidate]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Candidate, session)

    async def get_by_email(self, email: str) -> Optional[Candidate]:
        result = await self.session.execute(
            select(Candidate).where(Candidate.email == email.lower())
        )
        return result.scalar_one_or_none()

    async def get_profile(self, candidate_id: UUID) -> Optional[Candidate]:
        result = await self.session.execute(
            select(Candidate)
            .options(
                selectinload(Candidate.experiences),
                selectinload(Candidate.education),
                selectinload(Candidate.certifications),
                selectinload(Candidate.projects),
                selectinload(Candidate.resumes).selectinload(Resume.skills).selectinload(ResumeSkill.skill),
            )
            .where(Candidate.id == candidate_id)
        )
        return result.scalar_one_or_none()

    async def search(
        self,
        *,
        created_by: Optional[UUID] = None,
        search: Optional[str] = None,
        min_experience: Optional[float] = None,
        max_experience: Optional[float] = None,
        location: Optional[str] = None,
        skill_names: Optional[list[str]] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        offset: int = 0,
        limit: int = 20,
    ) -> Tuple[Sequence[Candidate], int]:
        stmt: Select = select(Candidate)
        count_stmt = select(func.count()).select_from(Candidate)

        filters = []
        if created_by:
            filters.append(Candidate.created_by == created_by)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    Candidate.full_name.ilike(pattern),
                    Candidate.email.ilike(pattern),
                    Candidate.current_title.ilike(pattern),
                )
            )
        if min_experience is not None:
            filters.append(Candidate.total_experience_years >= min_experience)
        if max_experience is not None:
            filters.append(Candidate.total_experience_years <= max_experience)
        if location:
            filters.append(Candidate.location.ilike(f"%{location}%"))

        if skill_names:
            normalized = [s.strip().lower() for s in skill_names if s.strip()]
            skill_subq = (
                select(Resume.candidate_id)
                .join(ResumeSkill, ResumeSkill.resume_id == Resume.id)
                .join(Skill, Skill.id == ResumeSkill.skill_id)
                .where(Skill.name_normalized.in_(normalized))
                .distinct()
            )
            filters.append(Candidate.id.in_(skill_subq))

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_column = getattr(Candidate, sort_by, Candidate.created_at)
        if sort_order.lower() == "asc":
            stmt = stmt.order_by(sort_column.asc())
        else:
            stmt = stmt.order_by(sort_column.desc())

        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        total_result = await self.session.execute(count_stmt)
        return result.scalars().all(), int(total_result.scalar_one())

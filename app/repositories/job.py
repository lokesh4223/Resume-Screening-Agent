"""Job description and skill repositories."""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.job_description import JobDescription
from app.db.models.skill import JobSkill, Skill
from app.repositories.base import BaseRepository


class JobDescriptionRepository(BaseRepository[JobDescription]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(JobDescription, session)

    async def get_with_skills(self, job_id: UUID) -> Optional[JobDescription]:
        result = await self.session.execute(
            select(JobDescription)
            .options(selectinload(JobDescription.skills).selectinload(JobSkill.skill))
            .where(JobDescription.id == job_id)
        )
        return result.scalar_one_or_none()

    async def list_for_recruiter(
        self,
        recruiter_id: UUID,
        *,
        status: Optional[str] = None,
        offset: int = 0,
        limit: int = 50,
    ) -> Sequence[JobDescription]:
        stmt = select(JobDescription).where(JobDescription.recruiter_id == recruiter_id)
        if status:
            stmt = stmt.where(JobDescription.status == status)
        stmt = stmt.order_by(JobDescription.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_for_recruiter(self, recruiter_id: UUID, status: Optional[str] = None) -> int:
        from sqlalchemy import func

        stmt = select(func.count()).select_from(JobDescription).where(
            JobDescription.recruiter_id == recruiter_id
        )
        if status:
            stmt = stmt.where(JobDescription.status == status)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())


class SkillRepository(BaseRepository[Skill]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Skill, session)

    async def get_or_create(self, name: str, category: str = "technical") -> Skill:
        normalized = name.strip().lower()
        result = await self.session.execute(
            select(Skill).where(Skill.name_normalized == normalized)
        )
        skill = result.scalar_one_or_none()
        if skill:
            return skill
        skill = Skill(name=name.strip(), name_normalized=normalized, category=category)
        return await self.create(skill)

    async def get_by_names(self, names: list[str]) -> Sequence[Skill]:
        normalized = [n.strip().lower() for n in names]
        result = await self.session.execute(
            select(Skill).where(Skill.name_normalized.in_(normalized))
        )
        return result.scalars().all()

    async def top_skills(self, limit: int = 20) -> list[dict]:
        from sqlalchemy import func
        from app.db.models.skill import ResumeSkill

        result = await self.session.execute(
            select(Skill.name, func.count(ResumeSkill.id).label("count"))
            .join(ResumeSkill, ResumeSkill.skill_id == Skill.id)
            .group_by(Skill.name)
            .order_by(func.count(ResumeSkill.id).desc())
            .limit(limit)
        )
        return [{"name": row[0], "count": row[1]} for row in result.all()]

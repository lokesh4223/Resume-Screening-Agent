"""Resume revision repository."""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.resume_revision import ResumeRevision
from app.repositories.base import BaseRepository


class ResumeRevisionRepository(BaseRepository[ResumeRevision]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ResumeRevision, session)

    async def next_version(self, resume_id: UUID) -> int:
        result = await self.session.execute(
            select(func.max(ResumeRevision.version_number)).where(
                ResumeRevision.resume_id == resume_id
            )
        )
        current = result.scalar_one_or_none()
        return int(current or 0) + 1

    async def list_for_resume(self, resume_id: UUID, user_id: UUID) -> Sequence[ResumeRevision]:
        result = await self.session.execute(
            select(ResumeRevision)
            .where(
                ResumeRevision.resume_id == resume_id,
                ResumeRevision.user_id == user_id,
            )
            .order_by(ResumeRevision.version_number.desc())
        )
        return result.scalars().all()

    async def get_for_user(self, revision_id: UUID, user_id: UUID) -> Optional[ResumeRevision]:
        result = await self.session.execute(
            select(ResumeRevision).where(
                ResumeRevision.id == revision_id,
                ResumeRevision.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def clear_default(self, resume_id: UUID, user_id: UUID) -> None:
        await self.session.execute(
            update(ResumeRevision)
            .where(
                ResumeRevision.resume_id == resume_id,
                ResumeRevision.user_id == user_id,
            )
            .values(is_default=False)
        )

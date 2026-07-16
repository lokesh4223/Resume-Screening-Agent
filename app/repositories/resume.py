"""Resume repository."""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.resume import Resume
from app.repositories.base import BaseRepository


class ResumeRepository(BaseRepository[Resume]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Resume, session)

    async def get_by_hash(self, file_hash: str, uploaded_by: UUID) -> Optional[Resume]:
        result = await self.session.execute(
            select(Resume).where(
                Resume.file_hash == file_hash,
                Resume.uploaded_by == uploaded_by,
                Resume.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_active(self, resume_id: UUID) -> Optional[Resume]:
        result = await self.session.execute(
            select(Resume)
            .options(selectinload(Resume.skills))
            .where(Resume.id == resume_id, Resume.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        offset: int = 0,
        limit: int = 50,
        parse_status: Optional[str] = None,
    ) -> Sequence[Resume]:
        stmt = select(Resume).where(
            Resume.uploaded_by == user_id,
            Resume.is_deleted.is_(False),
        )
        if parse_status:
            stmt = stmt.where(Resume.parse_status == parse_status)
        stmt = stmt.order_by(Resume.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_for_user(self, user_id: UUID, parse_status: Optional[str] = None) -> int:
        from sqlalchemy import func

        stmt = select(func.count()).select_from(Resume).where(
            Resume.uploaded_by == user_id,
            Resume.is_deleted.is_(False),
        )
        if parse_status:
            stmt = stmt.where(Resume.parse_status == parse_status)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def list_by_ids(self, resume_ids: Sequence[UUID]) -> Sequence[Resume]:
        result = await self.session.execute(
            select(Resume).where(Resume.id.in_(list(resume_ids)), Resume.is_deleted.is_(False))
        )
        return result.scalars().all()

    async def list_parsed_for_user(self, user_id: UUID) -> Sequence[Resume]:
        result = await self.session.execute(
            select(Resume).where(
                Resume.uploaded_by == user_id,
                Resume.is_deleted.is_(False),
                Resume.parse_status == "completed",
            )
        )
        return result.scalars().all()

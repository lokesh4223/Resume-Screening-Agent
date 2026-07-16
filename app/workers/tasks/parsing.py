"""Celery parsing tasks."""

from __future__ import annotations

import asyncio
from uuid import UUID

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(name="app.workers.tasks.parsing.parse_resume_task", bind=True, max_retries=2)
def parse_resume_task(self, resume_id: str, user_id: str, force: bool = False) -> dict:
    from sqlalchemy import select

    from app.db.models.user import User
    from app.db.session import AsyncSessionLocal
    from app.services.resume_service import ResumeService

    async def _inner() -> dict:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).where(User.id == UUID(user_id)))
            user = result.scalar_one()
            service = ResumeService(session)
            resume = await service.parse_resume(UUID(resume_id), user, force=force)
            await session.commit()
            return {
                "resume_id": str(resume.id),
                "parse_status": resume.parse_status,
                "candidate_id": str(resume.candidate_id) if resume.candidate_id else None,
            }

    try:
        return asyncio.run(_inner())
    except Exception as exc:
        logger.exception("parse_task_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=5)

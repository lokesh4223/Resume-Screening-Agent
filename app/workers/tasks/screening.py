"""Celery screening tasks."""

from __future__ import annotations

import asyncio
from typing import Optional
from uuid import UUID

from app.core.logging import get_logger
from app.db.session import SyncSessionLocal
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


def _run_async(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@celery_app.task(name="app.workers.tasks.screening.analyze_resume_task", bind=True, max_retries=2)
def analyze_resume_task(
    self,
    resume_id: str,
    job_id: str,
    user_id: str,
    generate_feedback: bool = True,
) -> dict:
    """Analyze a single resume against a job description."""
    from sqlalchemy import select

    from app.db.models.user import User
    from app.db.session import AsyncSessionLocal
    from app.services.screening_service import ScreeningService

    async def _inner() -> dict:
        async with AsyncSessionLocal() as session:
            try:
                result = await session.execute(select(User).where(User.id == UUID(user_id)))
                user = result.scalar_one()
                service = ScreeningService(session)
                data = await service.analyze_pair(
                    UUID(resume_id),
                    UUID(job_id),
                    user,
                    generate_ai_feedback=generate_feedback,
                )
                await session.commit()
                return {
                    "analysis_id": str(data["analysis"].id),
                    "ats_report_id": str(data["ats_report"].id),
                    "match_percentage": data["analysis"].match_percentage,
                    "overall_ats": data["ats_report"].overall_score,
                }
            except Exception:
                await session.rollback()
                raise

    try:
        return asyncio.run(_inner())
    except Exception as exc:
        logger.exception("analyze_task_failed", error=str(exc))
        raise self.retry(exc=exc, countdown=10)


@celery_app.task(name="app.workers.tasks.screening.bulk_analyze_task", bind=True)
def bulk_analyze_task(
    self,
    job_id: str,
    user_id: str,
    resume_ids: Optional[list[str]] = None,
    generate_feedback: bool = False,
) -> dict:
    """Analyze many resumes against one job."""
    from sqlalchemy import select

    from app.db.models.user import User
    from app.db.session import AsyncSessionLocal
    from app.repositories.resume import ResumeRepository
    from app.services.screening_service import ScreeningService

    async def _inner() -> dict:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).where(User.id == UUID(user_id)))
            user = result.scalar_one()
            service = ScreeningService(session)
            repo = ResumeRepository(session)

            if resume_ids:
                resumes = await repo.list_by_ids([UUID(r) for r in resume_ids])
            else:
                resumes = await repo.list_parsed_for_user(user.id)

            results = []
            for resume in resumes:
                try:
                    data = await service.analyze_pair(
                        resume.id,
                        UUID(job_id),
                        user,
                        generate_ai_feedback=generate_feedback,
                    )
                    results.append({
                        "resume_id": str(resume.id),
                        "analysis_id": str(data["analysis"].id),
                        "match_percentage": data["analysis"].match_percentage,
                    })
                except Exception as exc:
                    results.append({"resume_id": str(resume.id), "error": str(exc)})
            await session.commit()
            return {"processed": len(results), "results": results}

    return asyncio.run(_inner())

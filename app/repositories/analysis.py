"""Analysis, ATS, ranking, feedback, and audit repositories."""

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.analysis import ATSReport, CandidateRanking, RecruiterFeedback, ResumeAnalysis
from app.db.models.audit import AuditLog
from app.db.models.candidate import Candidate
from app.repositories.base import BaseRepository


class AnalysisRepository(BaseRepository[ResumeAnalysis]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ResumeAnalysis, session)

    async def get_by_resume_and_job(
        self, resume_id: UUID, job_id: UUID
    ) -> Optional[ResumeAnalysis]:
        result = await self.session.execute(
            select(ResumeAnalysis).where(
                ResumeAnalysis.resume_id == resume_id,
                ResumeAnalysis.job_description_id == job_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_job(self, job_id: UUID) -> Sequence[ResumeAnalysis]:
        result = await self.session.execute(
            select(ResumeAnalysis)
            .where(ResumeAnalysis.job_description_id == job_id)
            .order_by(ResumeAnalysis.match_percentage.desc())
        )
        return result.scalars().all()

    async def average_score(self) -> float:
        result = await self.session.execute(select(func.avg(ResumeAnalysis.match_percentage)))
        value = result.scalar_one_or_none()
        return float(value or 0.0)


class ATSReportRepository(BaseRepository[ATSReport]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ATSReport, session)

    async def get_by_resume_and_job(
        self, resume_id: UUID, job_id: UUID
    ) -> Optional[ATSReport]:
        result = await self.session.execute(
            select(ATSReport).where(
                ATSReport.resume_id == resume_id,
                ATSReport.job_description_id == job_id,
            )
        )
        return result.scalar_one_or_none()

    async def average_overall(self) -> float:
        result = await self.session.execute(select(func.avg(ATSReport.overall_score)))
        value = result.scalar_one_or_none()
        return float(value or 0.0)


class RankingRepository(BaseRepository[CandidateRanking]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(CandidateRanking, session)

    async def delete_for_job(self, job_id: UUID) -> None:
        await self.session.execute(
            delete(CandidateRanking).where(CandidateRanking.job_description_id == job_id)
        )

    async def list_for_job(
        self, job_id: UUID, *, limit: int = 100
    ) -> Sequence[CandidateRanking]:
        result = await self.session.execute(
            select(CandidateRanking)
            .options(selectinload(CandidateRanking.candidate))
            .where(CandidateRanking.job_description_id == job_id)
            .order_by(CandidateRanking.rank.asc())
            .limit(limit)
        )
        return result.scalars().all()


class FeedbackRepository(BaseRepository[RecruiterFeedback]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(RecruiterFeedback, session)

    async def get_latest(
        self, candidate_id: UUID, job_id: Optional[UUID] = None
    ) -> Optional[RecruiterFeedback]:
        stmt = select(RecruiterFeedback).where(RecruiterFeedback.candidate_id == candidate_id)
        if job_id:
            stmt = stmt.where(RecruiterFeedback.job_description_id == job_id)
        stmt = stmt.order_by(RecruiterFeedback.created_at.desc()).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AuditLog, session)

    async def log(
        self,
        *,
        action: str,
        resource_type: str,
        user_id: Optional[UUID] = None,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[dict] = None,
        status: str = "success",
        message: Optional[str] = None,
    ) -> AuditLog:
        entry = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            status=status,
            message=message,
        )
        return await self.create(entry)

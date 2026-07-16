"""Job description service."""

from __future__ import annotations

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.parsers.jd_parser import parse_job_description
from app.core.exceptions import ForbiddenError, NotFoundError
from app.db.models.job_description import JobDescription
from app.db.models.skill import JobSkill
from app.db.models.user import User
from app.repositories.analysis import AuditLogRepository
from app.repositories.job import JobDescriptionRepository, SkillRepository
from app.schemas.job import JobCreateRequest, JobUpdateRequest


class JobService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.jobs = JobDescriptionRepository(session)
        self.skills = SkillRepository(session)
        self.audit = AuditLogRepository(session)

    async def create(self, payload: JobCreateRequest, user: User) -> JobDescription:
        parsed = parse_job_description(payload.raw_text, title=payload.title)
        job = JobDescription(
            recruiter_id=user.id,
            title=payload.title,
            company=payload.company or parsed.get("company"),
            raw_text=payload.raw_text,
            location=payload.location,
            employment_type=payload.employment_type,
            seniority_level=parsed.get("seniority_level"),
            industry=parsed.get("industry"),
            min_experience_years=parsed.get("min_experience_years"),
            max_experience_years=parsed.get("max_experience_years"),
            education_requirement=parsed.get("education_requirement"),
            responsibilities=parsed.get("responsibilities"),
            required_skills=parsed.get("required_skills"),
            preferred_skills=parsed.get("preferred_skills"),
            keywords=parsed.get("keywords"),
            certifications=parsed.get("certifications"),
            technologies=parsed.get("technologies"),
            tools=parsed.get("tools"),
            parsed_data=parsed,
            status="active",
            openings=payload.openings,
        )
        job = await self.jobs.create(job)
        await self._sync_skills(job, parsed)
        await self.audit.log(
            action="job.create",
            resource_type="job_description",
            user_id=user.id,
            resource_id=str(job.id),
        )
        return job

    async def analyze(self, job_id: UUID, user: User) -> JobDescription:
        job = await self.get_job(job_id, user)
        parsed = parse_job_description(job.raw_text, title=job.title)
        job.seniority_level = parsed.get("seniority_level")
        job.industry = parsed.get("industry")
        job.min_experience_years = parsed.get("min_experience_years")
        job.max_experience_years = parsed.get("max_experience_years")
        job.education_requirement = parsed.get("education_requirement")
        job.responsibilities = parsed.get("responsibilities")
        job.required_skills = parsed.get("required_skills")
        job.preferred_skills = parsed.get("preferred_skills")
        job.keywords = parsed.get("keywords")
        job.certifications = parsed.get("certifications")
        job.technologies = parsed.get("technologies")
        job.tools = parsed.get("tools")
        job.parsed_data = parsed
        await self._sync_skills(job, parsed)
        return await self.jobs.save(job)

    async def get_job(self, job_id: UUID, user: User) -> JobDescription:
        job = await self.jobs.get_with_skills(job_id)
        if not job:
            raise NotFoundError("Job description not found")
        if job.recruiter_id != user.id and user.role != "admin":
            raise ForbiddenError("Not allowed to access this job description")
        return job

    async def list_jobs(
        self,
        user: User,
        *,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[Sequence[JobDescription], int]:
        offset = (page - 1) * page_size
        items = await self.jobs.list_for_recruiter(
            user.id, status=status, offset=offset, limit=page_size
        )
        total = await self.jobs.count_for_recruiter(user.id, status=status)
        return items, total

    async def update(self, job_id: UUID, payload: JobUpdateRequest, user: User) -> JobDescription:
        job = await self.get_job(job_id, user)
        data = payload.model_dump(exclude_unset=True)
        reparse = False
        for key, value in data.items():
            setattr(job, key, value)
            if key == "raw_text":
                reparse = True
        job = await self.jobs.save(job)
        if reparse:
            job = await self.analyze(job.id, user)
        return job

    async def delete(self, job_id: UUID, user: User) -> None:
        job = await self.get_job(job_id, user)
        job.status = "archived"
        await self.jobs.save(job)

    async def _sync_skills(self, job: JobDescription, parsed: dict) -> None:
        from sqlalchemy import select

        existing = await self.session.execute(
            select(JobSkill).where(JobSkill.job_description_id == job.id)
        )
        for js in existing.scalars().all():
            await self.session.delete(js)
        await self.session.flush()

        required = parsed.get("required_skills") or []
        preferred = parsed.get("preferred_skills") or []
        for name in required:
            skill = await self.skills.get_or_create(str(name), category="technical")
            self.session.add(
                JobSkill(
                    job_description_id=job.id,
                    skill_id=skill.id,
                    is_required=True,
                    weight=1.0,
                )
            )
        for name in preferred:
            if name in required:
                continue
            skill = await self.skills.get_or_create(str(name), category="technical")
            self.session.add(
                JobSkill(
                    job_description_id=job.id,
                    skill_id=skill.id,
                    is_required=False,
                    weight=0.5,
                )
            )
        await self.session.flush()

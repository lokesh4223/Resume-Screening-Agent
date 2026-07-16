"""Candidate dashboard service."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.db.models.user import User
from app.repositories.candidate import CandidateRepository
from app.schemas.candidate import CandidateFilterParams, CandidateProfileResponse, CandidateSkillResponse


class CandidateService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.candidates = CandidateRepository(session)

    async def list_candidates(self, user: User, params: CandidateFilterParams):
        skill_names = None
        if params.skills:
            skill_names = [s.strip() for s in params.skills.split(",") if s.strip()]

        offset = (params.page - 1) * params.page_size
        items, total = await self.candidates.search(
            created_by=user.id if user.role != "admin" else None,
            search=params.search,
            min_experience=params.min_experience,
            max_experience=params.max_experience,
            location=params.location,
            skill_names=skill_names,
            sort_by=params.sort_by,
            sort_order=params.sort_order,
            offset=offset,
            limit=params.page_size,
        )
        pages = max(1, (total + params.page_size - 1) // params.page_size)
        return items, total, pages

    async def get_profile(self, candidate_id: UUID, user: User) -> CandidateProfileResponse:
        candidate = await self.candidates.get_profile(candidate_id)
        if not candidate:
            raise NotFoundError("Candidate not found")
        if user.role != "admin" and candidate.created_by and candidate.created_by != user.id:
            raise NotFoundError("Candidate not found")

        skills: list[CandidateSkillResponse] = []
        seen: set[str] = set()
        for resume in candidate.resumes or []:
            for rs in resume.skills or []:
                name = rs.skill.name if rs.skill else ""
                if not name or name.lower() in seen:
                    continue
                seen.add(name.lower())
                skills.append(
                    CandidateSkillResponse(
                        name=name,
                        category=rs.skill.category if rs.skill else "technical",
                        is_technical=rs.is_technical,
                        proficiency=rs.proficiency,
                    )
                )

        return CandidateProfileResponse(
            id=candidate.id,
            full_name=candidate.full_name,
            email=candidate.email,
            phone=candidate.phone,
            address=candidate.address,
            linkedin_url=candidate.linkedin_url,
            github_url=candidate.github_url,
            portfolio_url=candidate.portfolio_url,
            summary=candidate.summary,
            total_experience_years=candidate.total_experience_years,
            current_title=candidate.current_title,
            location=candidate.location,
            languages=candidate.languages,
            experiences=candidate.experiences or [],
            education=candidate.education or [],
            certifications=candidate.certifications or [],
            projects=candidate.projects or [],
            skills=skills,
            created_at=candidate.created_at,
        )

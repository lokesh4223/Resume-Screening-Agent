"""Resume upload, parse, and candidate hydration services."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.parsers import extract_text
from app.ai.parsers.resume_parser import parse_resume
from app.core.exceptions import FileValidationError, NotFoundError
from app.core.logging import get_logger
from app.db.models.candidate import Candidate
from app.db.models.certification import Certification
from app.db.models.education import CandidateEducation
from app.db.models.experience import CandidateExperience
from app.db.models.project import Project
from app.db.models.resume import Resume
from app.db.models.skill import ResumeSkill
from app.db.models.user import User
from app.repositories.analysis import AuditLogRepository
from app.repositories.candidate import CandidateRepository
from app.repositories.job import SkillRepository
from app.repositories.resume import ResumeRepository
from app.utils.files import validate_resume_upload
from app.utils.storage import get_storage_service
from fastapi import UploadFile

logger = get_logger(__name__)


def _parse_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m", "%Y"):
        try:
            dt = datetime.strptime(text[: len(fmt.replace("%", "0"))], fmt)
            return dt.date()
        except ValueError:
            continue
    return None


class ResumeService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.resumes = ResumeRepository(session)
        self.candidates = CandidateRepository(session)
        self.skills = SkillRepository(session)
        self.audit = AuditLogRepository(session)
        self.storage = get_storage_service()

    async def upload(
        self,
        file: UploadFile,
        user: User,
        *,
        parse_now: bool = True,
    ) -> Resume:
        data = await validate_resume_upload(file)
        file_hash = self.storage.compute_hash(data)

        existing = await self.resumes.get_by_hash(file_hash, user.id)
        if existing:
            # Return the original record; caller treats it as a duplicate upload.
            existing.is_duplicate = True
            return existing

        stored_filename, storage_path = await self.storage.save_resume(data, file.filename or "resume.pdf")
        content_type = file.content_type or "application/octet-stream"

        resume = Resume(
            uploaded_by=user.id,
            original_filename=file.filename or stored_filename,
            stored_filename=stored_filename,
            storage_path=storage_path,
            content_type=content_type,
            file_size=len(data),
            file_hash=file_hash,
            parse_status="pending",
            is_duplicate=False,
            is_deleted=False,
        )
        resume = await self.resumes.create(resume)

        if parse_now:
            resume = await self.parse_resume(resume.id, user)

        await self.audit.log(
            action="resume.upload",
            resource_type="resume",
            user_id=user.id,
            resource_id=str(resume.id),
            details={"filename": resume.original_filename, "size": resume.file_size},
        )
        return resume

    async def upload_many(
        self,
        files: list[UploadFile],
        user: User,
    ) -> dict[str, list]:
        uploaded: list[Resume] = []
        duplicates: list[Resume] = []
        errors: list[dict] = []

        for file in files:
            try:
                resume = await self.upload(file, user, parse_now=True)
                if resume.is_duplicate and resume.parse_status != "pending":
                    # freshly marked duplicate of existing
                    duplicates.append(resume)
                else:
                    uploaded.append(resume)
            except Exception as exc:
                errors.append({"filename": file.filename, "error": str(exc)})

        return {"uploaded": uploaded, "duplicates": duplicates, "errors": errors}

    async def parse_resume(self, resume_id: UUID, user: User, *, force: bool = False) -> Resume:
        resume = await self.resumes.get_active(resume_id)
        if not resume or resume.uploaded_by != user.id:
            raise NotFoundError("Resume not found")

        if resume.parse_status == "completed" and not force:
            return resume

        resume.parse_status = "processing"
        await self.resumes.save(resume)

        try:
            data = await self.storage.read_resume(resume.storage_path, resume.stored_filename)
            text = extract_text(data, resume.original_filename)
            parsed = parse_resume(text)
            resume.raw_text = text
            resume.parsed_data = parsed
            resume.parse_status = "completed"
            resume.parse_error = None

            candidate = await self._upsert_candidate(parsed, user)
            resume.candidate_id = candidate.id
            await self._sync_skills(resume, parsed)
            await self.resumes.save(resume)
        except Exception as exc:
            logger.exception("resume_parse_failed", resume_id=str(resume_id), error=str(exc))
            resume.parse_status = "failed"
            resume.parse_error = str(exc)
            await self.resumes.save(resume)
            raise

        return resume

    async def get_resume(self, resume_id: UUID, user: User) -> Resume:
        resume = await self.resumes.get_active(resume_id)
        if not resume or (resume.uploaded_by != user.id and user.role != "admin"):
            raise NotFoundError("Resume not found")
        return resume

    async def list_resumes(
        self,
        user: User,
        *,
        page: int = 1,
        page_size: int = 20,
        parse_status: Optional[str] = None,
    ) -> tuple[Sequence[Resume], int]:
        offset = (page - 1) * page_size
        items = await self.resumes.list_for_user(
            user.id, offset=offset, limit=page_size, parse_status=parse_status
        )
        total = await self.resumes.count_for_user(user.id, parse_status=parse_status)
        return items, total

    async def delete_resume(self, resume_id: UUID, user: User) -> None:
        resume = await self.get_resume(resume_id, user)
        resume.is_deleted = True
        await self.resumes.save(resume)
        try:
            await self.storage.delete_resume(resume.storage_path, resume.stored_filename)
        except Exception as exc:
            logger.warning("storage_delete_failed", error=str(exc))
        await self.audit.log(
            action="resume.delete",
            resource_type="resume",
            user_id=user.id,
            resource_id=str(resume_id),
        )

    async def download(self, resume_id: UUID, user: User) -> tuple[bytes, str, str]:
        resume = await self.get_resume(resume_id, user)
        data = await self.storage.read_resume(resume.storage_path, resume.stored_filename)
        return data, resume.original_filename, resume.content_type

    async def preview_text(self, resume_id: UUID, user: User) -> str:
        resume = await self.get_resume(resume_id, user)
        if resume.raw_text:
            return resume.raw_text
        data = await self.storage.read_resume(resume.storage_path, resume.stored_filename)
        return extract_text(data, resume.original_filename)

    async def _upsert_candidate(self, parsed: dict[str, Any], user: User) -> Candidate:
        email = (parsed.get("email") or "").lower() or None
        candidate = None
        if email:
            candidate = await self.candidates.get_by_email(email)

        if candidate is None:
            candidate = Candidate(
                full_name=parsed.get("full_name") or "Unknown Candidate",
                email=email,
                created_by=user.id,
            )
            candidate = await self.candidates.create(candidate)
        else:
            # Clear related entities for re-parse
            for collection in (
                candidate.experiences,
                candidate.education,
                candidate.certifications,
                candidate.projects,
            ):
                # Relationships may not be loaded; load profile
                pass

        profile = await self.candidates.get_profile(candidate.id) or candidate
        profile.full_name = parsed.get("full_name") or profile.full_name
        profile.email = email or profile.email
        profile.phone = parsed.get("phone") or profile.phone
        profile.address = parsed.get("address") or profile.address
        profile.linkedin_url = parsed.get("linkedin_url") or profile.linkedin_url
        profile.github_url = parsed.get("github_url") or profile.github_url
        profile.portfolio_url = parsed.get("portfolio_url") or profile.portfolio_url
        profile.summary = parsed.get("summary") or profile.summary
        profile.total_experience_years = parsed.get("total_experience_years")
        profile.current_title = parsed.get("current_title")
        profile.languages = parsed.get("languages") if isinstance(parsed.get("languages"), str) else (
            ", ".join(parsed["languages"]) if isinstance(parsed.get("languages"), list) else profile.languages
        )
        profile.created_by = user.id

        # Replace child records
        for exp in list(getattr(profile, "experiences", []) or []):
            await self.session.delete(exp)
        for edu in list(getattr(profile, "education", []) or []):
            await self.session.delete(edu)
        for cert in list(getattr(profile, "certifications", []) or []):
            await self.session.delete(cert)
        for proj in list(getattr(profile, "projects", []) or []):
            await self.session.delete(proj)
        await self.session.flush()

        for exp in parsed.get("experience") or []:
            self.session.add(
                CandidateExperience(
                    candidate_id=profile.id,
                    company_name=exp.get("company_name") or "Unknown",
                    job_title=exp.get("job_title") or "Unknown",
                    location=exp.get("location"),
                    start_date=_parse_date(exp.get("start_date")),
                    end_date=_parse_date(exp.get("end_date")),
                    is_current=bool(exp.get("is_current")),
                    is_internship=bool(exp.get("is_internship")),
                    description=exp.get("description"),
                    achievements=exp.get("achievements")
                    if isinstance(exp.get("achievements"), str)
                    else None,
                )
            )

        for edu in parsed.get("education") or []:
            cgpa = edu.get("cgpa")
            try:
                cgpa_val = float(cgpa) if cgpa is not None else None
            except (TypeError, ValueError):
                cgpa_val = None
            self.session.add(
                CandidateEducation(
                    candidate_id=profile.id,
                    institution=edu.get("institution") or "Unknown",
                    degree=edu.get("degree"),
                    field_of_study=edu.get("field_of_study"),
                    start_date=_parse_date(edu.get("start_date")),
                    end_date=_parse_date(edu.get("end_date")),
                    cgpa=cgpa_val,
                    description=edu.get("description"),
                )
            )

        for cert in parsed.get("certifications") or []:
            self.session.add(
                Certification(
                    candidate_id=profile.id,
                    name=cert.get("name") or "Certification",
                    issuing_organization=cert.get("issuing_organization"),
                    issue_date=_parse_date(cert.get("issue_date")),
                    expiry_date=_parse_date(cert.get("expiry_date")),
                    credential_id=cert.get("credential_id"),
                    credential_url=cert.get("credential_url"),
                )
            )

        for proj in parsed.get("projects") or []:
            techs = proj.get("technologies")
            if isinstance(techs, str):
                techs = [t.strip() for t in techs.split(",") if t.strip()]
            self.session.add(
                Project(
                    candidate_id=profile.id,
                    name=proj.get("name") or "Project",
                    description=proj.get("description"),
                    technologies=techs,
                    url=proj.get("url"),
                    achievements=proj.get("achievements")
                    if isinstance(proj.get("achievements"), str)
                    else None,
                )
            )

        await self.candidates.save(profile)
        return profile

    async def _sync_skills(self, resume: Resume, parsed: dict[str, Any]) -> None:
        from sqlalchemy import select

        existing = await self.session.execute(
            select(ResumeSkill).where(ResumeSkill.resume_id == resume.id)
        )
        for rs in existing.scalars().all():
            await self.session.delete(rs)
        await self.session.flush()

        technical = set(parsed.get("technical_skills") or [])
        soft = set(parsed.get("soft_skills") or [])
        all_skills = list(dict.fromkeys((parsed.get("skills") or []) + list(technical) + list(soft)))

        for name in all_skills:
            if not name or not str(name).strip():
                continue
            is_tech = str(name).lower() in {s.lower() for s in technical} or str(name).lower() not in {
                s.lower() for s in soft
            }
            category = "technical" if is_tech else "soft"
            skill = await self.skills.get_or_create(str(name), category=category)
            self.session.add(
                ResumeSkill(
                    resume_id=resume.id,
                    skill_id=skill.id,
                    is_technical=is_tech,
                    source="parsed",
                )
            )
        await self.session.flush()

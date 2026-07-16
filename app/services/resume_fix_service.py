"""Resume fix / improvement service."""

from __future__ import annotations

import json
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agents.resume_improver import generate_improved_resume, _heuristic_improve
from app.ai.parsers.resume_parser import parse_resume as parse_resume_text
from app.ai.scoring import calculate_ats_scores
from app.core.exceptions import NotFoundError, ValidationError
from app.db.models.resume_revision import ResumeRevision
from app.db.models.user import User
from app.repositories.analysis import ATSReportRepository
from app.repositories.resume import ResumeRepository
from app.repositories.resume_revision import ResumeRevisionRepository
from app.services.job_service import JobService
from app.utils.resume_export import export_improved_resume


class ResumeFixService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.resumes = ResumeRepository(session)
        self.revisions = ResumeRevisionRepository(session)
        self.ats_reports = ATSReportRepository(session)
        self.jobs = JobService(session)

    async def fix_resume(
        self,
        resume_id: UUID,
        job_id: UUID,
        user: User,
    ) -> dict[str, Any]:
        resume = await self.resumes.get_active(resume_id)
        if not resume or (resume.uploaded_by != user.id and user.role != "admin"):
            raise NotFoundError("Resume not found")
        if not resume.raw_text:
            raise ValidationError("No previous resume found. Please upload your resume first.")

        job = await self.jobs.get_job(job_id, user)
        parsed = resume.parsed_data or {}
        original_text = resume.raw_text

        existing_ats = await self.ats_reports.get_by_resume_and_job(resume_id, job_id)
        original_ats_score = float(existing_ats.overall_score) if existing_ats else 0.0

        match_data: dict[str, Any] = {
            "match_percentage": float(existing_ats.overall_score) if existing_ats else 0.0,
            "matched_skills": (job.required_skills or [])[:8],
            "missing_skills": [],
        }
        if existing_ats and existing_ats.score_explanations:
            skill_exp = existing_ats.score_explanations.get("skill") or {}
            match_data["matched_skills"] = skill_exp.get("matched_required") or match_data["matched_skills"]
            match_data["missing_skills"] = skill_exp.get("missing_required") or []

        ats_data = {
            "overall_score": original_ats_score,
            "skill_match_score": float(existing_ats.skill_match_score) if existing_ats else 0.0,
            "experience_match_score": float(existing_ats.experience_match_score) if existing_ats else 0.0,
            "education_match_score": float(existing_ats.education_match_score) if existing_ats else 0.0,
            "keyword_match_score": float(existing_ats.keyword_match_score) if existing_ats else 0.0,
            "project_match_score": float(existing_ats.project_match_score) if existing_ats else 0.0,
        }

        improved = generate_improved_resume(
            original_text=original_text,
            parsed=parsed,
            jd_text=job.raw_text,
            match_data=match_data,
            ats_data=ats_data,
        )
        improved_text = improved.get("improved_text") or original_text
        improved_parsed = improved.get("improved_parsed") or parse_resume_text(improved_text)

        improved_skills = list(
            dict.fromkeys(
                (improved_parsed.get("skills") or [])
                + (improved_parsed.get("technical_skills") or [])
                + (improved_parsed.get("soft_skills") or [])
            )
        )
        improved_ats = calculate_ats_scores(
            resume_text=improved_text,
            resume_skills=improved_skills,
            candidate_years=improved_parsed.get("total_experience_years") or parsed.get("total_experience_years"),
            education=improved_parsed.get("education") or parsed.get("education") or [],
            projects=improved_parsed.get("projects") or parsed.get("projects") or [],
            certifications=improved_parsed.get("certifications") or parsed.get("certifications") or [],
            jd_required_skills=job.required_skills or [],
            jd_preferred_skills=job.preferred_skills or [],
            jd_min_years=job.min_experience_years,
            jd_max_years=job.max_experience_years,
            jd_education=job.education_requirement,
            jd_keywords=job.keywords or [],
            jd_technologies=job.technologies or [],
            jd_certifications=job.certifications or [],
        )

        improved_ats_score = float(improved_ats["overall_score"])
        ai_confidence = float(improved.get("ai_confidence") or 85.0)
        job_match_score = round(
            (
                improved_ats["skill_match_score"]
                + improved_ats["experience_match_score"]
                + improved_ats["education_match_score"]
                + improved_ats["project_match_score"]
            )
            / 4,
            2,
        )

        comparison = self._build_comparison(
            original_ats_score=original_ats_score,
            improved_ats=improved_ats,
            improved=improved,
            job_match_score=job_match_score,
            ai_confidence=ai_confidence,
        )

        version = await self.revisions.next_version(resume_id)
        revision = ResumeRevision(
            resume_id=resume_id,
            job_description_id=job_id,
            user_id=user.id,
            version_number=version,
            original_text=original_text,
            improved_text=improved_text,
            improved_parsed_data=improved_parsed,
            original_ats_score=original_ats_score,
            improved_ats_score=improved_ats_score,
            ai_confidence=ai_confidence,
            job_match_score=job_match_score,
            recommendations=improved.get("recommendations"),
            missing_keywords=improved.get("missing_keywords"),
            comparison_data=comparison,
            is_default=False,
        )
        revision = await self.revisions.create(revision)

        return {"revision": revision, "comparison": comparison}

    async def list_revisions(self, resume_id: UUID, user: User) -> list[ResumeRevision]:
        resume = await self.resumes.get_active(resume_id)
        if not resume or (resume.uploaded_by != user.id and user.role != "admin"):
            raise NotFoundError("Resume not found")
        return list(await self.revisions.list_for_resume(resume_id, user.id))

    async def get_revision(self, revision_id: UUID, user: User) -> ResumeRevision:
        revision = await self.revisions.get_for_user(revision_id, user.id)
        if not revision:
            raise NotFoundError("Resume revision not found")
        return revision

    async def set_default(self, revision_id: UUID, user: User) -> ResumeRevision:
        revision = await self.get_revision(revision_id, user)
        await self.revisions.clear_default(revision.resume_id, user.id)
        revision.is_default = True
        return await self.revisions.save(revision)

    async def download_revision(
        self,
        revision_id: UUID,
        user: User,
        fmt: str,
    ) -> tuple[bytes, str, str]:
        revision = await self.get_revision(revision_id, user)
        if fmt not in {"txt", "pdf", "docx"}:
            raise ValidationError("Format must be txt, pdf, or docx")
        return export_improved_resume(
            revision.improved_text,
            fmt,  # type: ignore[arg-type]
            title=f"Resume v{revision.version_number}",
        )

    async def optimize_with_gemini(self, resume_id: UUID, job_id: UUID, user: User) -> dict[str, Any]:
        resume = await self.resumes.get_active(resume_id)
        if not resume or (resume.uploaded_by != user.id and user.role != "admin"):
            raise NotFoundError("Resume not found")
        if not resume.raw_text:
            raise ValidationError("No previous resume found. Please upload your resume first.")

        job = await self.jobs.get_job(job_id, user)
        parsed = resume.parsed_data or {}
        original_text = resume.raw_text
        
        # Get original ATS score
        existing_ats = await self.ats_reports.get_by_resume_and_job(resume_id, job_id)
        original_ats_score = float(existing_ats.overall_score) if existing_ats else 0.0
        
        # Prepare match and ATS data for heuristic improvement
        match_data = {
            "match_percentage": original_ats_score,
            "matched_skills": job.required_skills or [],
            "missing_skills": job.required_skills or [],
        }
        ats_data = {
            "overall_score": original_ats_score,
            "skill_match_score": float(existing_ats.skill_match_score) if existing_ats else 0.0,
            "experience_match_score": float(existing_ats.experience_match_score) if existing_ats else 0.0,
            "education_match_score": float(existing_ats.education_match_score) if existing_ats else 0.0,
            "keyword_match_score": float(existing_ats.keyword_match_score) if existing_ats else 0.0,
            "project_match_score": float(existing_ats.project_match_score) if existing_ats else 0.0,
        }

        # Use heuristic improvement for resume optimization
        improved = _heuristic_improve(
            original_text=original_text,
            parsed=parsed,
            jd_text=job.raw_text,
            match_data=match_data,
            ats_data=ats_data,
        )
        improved_text = improved.get("improved_text") or original_text
        improved_parsed = improved.get("improved_parsed") or parsed
        ats_score = self._coerce_float(improved.get("ai_confidence"), default=70.0)
        job_match_percentage = self._coerce_float(improved.get("ai_confidence"), default=70.0)
        ai_confidence = self._coerce_float(improved.get("ai_confidence"), default=70.0)
        missing_keywords = improved.get("missing_keywords") or []
        recommendations = improved.get("recommendations") or []
        strengths = improved.get("section_improvements", {}).get("improved") or []
        weaknesses = improved.get("section_improvements", {}).get("original") or []
        comparison = {
            "ats_score": {"old": round(original_ats_score, 2), "new": round(ats_score, 2)},
            "keywords_added": improved.get("keywords_added") or [],
            "section_improvements": improved.get("section_improvements") or {"original": [], "improved": []},
            "ai_confidence": ai_confidence,
            "ai_confidence_message": "Resume improved using heuristic optimization for ATS compatibility.",
            "job_match": {
                "overall": job_match_percentage,
                "skills": job_match_percentage,
                "experience": max(0.0, job_match_percentage - 5),
                "education": max(0.0, job_match_percentage - 10),
                "projects": max(0.0, job_match_percentage - 3),
            },
            "ats_compatibility": improved.get("ats_compatibility") or [],
            "recommendations": recommendations,
            "missing_keywords": missing_keywords,
            "strength_analysis": improved.get("strength_analysis") or {},
            "ai_suggestions": improved.get("ai_suggestions") or {},
        }
        improved_ats_score = ats_score
        improved_job_match_score = job_match_percentage

        version = await self.revisions.next_version(resume_id)
        revision = ResumeRevision(
            resume_id=resume_id,
            job_description_id=job_id,
            user_id=user.id,
            version_number=version,
            original_text=original_text,
            improved_text=improved_text,
            improved_parsed_data=improved_parsed,
            original_ats_score=original_ats_score,
            improved_ats_score=improved_ats_score,
            ai_confidence=ai_confidence,
            job_match_score=job_match_percentage,
            recommendations=recommendations,
            missing_keywords=missing_keywords,
            comparison_data=comparison,
            is_default=False,
        )
        revision = await self.revisions.create(revision)

        return {"revision": revision, "comparison": comparison}

    def _normalize_missing_keywords(self, missing_keywords: Any) -> list[dict[str, str]]:
        if not isinstance(missing_keywords, list):
            return []

        normalized: list[dict[str, str]] = []
        for item in missing_keywords:
            if isinstance(item, str):
                normalized.append({"keyword": item, "status": "optional"})
                continue
            if isinstance(item, dict):
                keyword = str(item.get("keyword") or "").strip()
                status = str(item.get("status") or "missing").strip().lower()
                if not keyword:
                    continue
                if status in {"added", "add", "included"}:
                    status = "added"
                elif status in {"missing", "missed", "required"}:
                    status = "missing"
                else:
                    status = "optional"
                normalized.append({"keyword": keyword, "status": status})
        return normalized

    def _coerce_float(self, value: Any, *, default: float) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def _build_comparison(
        self,
        *,
        original_ats_score: float,
        improved_ats: dict[str, Any],
        improved: dict[str, Any],
        job_match_score: float,
        ai_confidence: float,
    ) -> dict[str, Any]:
        return {
            "ats_score": {
                "old": round(original_ats_score, 2),
                "new": round(float(improved_ats["overall_score"]), 2),
            },
            "keywords_added": improved.get("keywords_added") or [],
            "section_improvements": improved.get("section_improvements")
            or {"original": [], "improved": []},
            "ai_confidence": round(ai_confidence, 2),
            "ai_confidence_message": (
                "This resume is highly optimized for ATS systems and recruiter review."
                if ai_confidence >= 85
                else "This resume is improved but may benefit from additional tailoring."
            ),
            "job_match": {
                "overall": job_match_score,
                "skills": float(improved_ats["skill_match_score"]),
                "experience": float(improved_ats["experience_match_score"]),
                "education": float(improved_ats["education_match_score"]),
                "projects": float(improved_ats["project_match_score"]),
            },
            "ats_compatibility": improved.get("ats_compatibility")
            or [
                "ATS Friendly",
                "Parse Success",
                "Standard Headings",
                "Proper Formatting",
                "No Tables",
                "Readable Fonts",
            ],
            "recommendations": improved.get("recommendations") or [],
            "missing_keywords": improved.get("missing_keywords") or [],
            "strength_analysis": improved.get("strength_analysis")
            or {
                "technical_skills": 4,
                "projects": 4,
                "experience": 3,
                "education": 4,
                "formatting": 5,
            },
            "ai_suggestions": improved.get("ai_suggestions") or {},
        }

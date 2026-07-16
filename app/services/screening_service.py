"""Screening, ATS, ranking, feedback, analytics, and export services."""

from __future__ import annotations

import math
from typing import Any, Optional, Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agents import generate_feedback
from app.ai.scoring import calculate_ats_scores
from app.ai.scoring.matcher import match_resume_to_job
from app.ai.scoring.ranking import rank_candidates
from app.core.exceptions import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.db.models.analysis import ATSReport, CandidateRanking, RecruiterFeedback, ResumeAnalysis
from app.db.models.candidate import Candidate
from app.db.models.resume import Resume
from app.db.models.user import User
from app.repositories.analysis import (
    AnalysisRepository,
    ATSReportRepository,
    AuditLogRepository,
    FeedbackRepository,
    RankingRepository,
)
from app.repositories.candidate import CandidateRepository
from app.repositories.job import JobDescriptionRepository, SkillRepository
from app.repositories.resume import ResumeRepository
from app.services.job_service import JobService
from app.utils.export import rankings_to_csv, rankings_to_pdf
from app.utils.storage import get_storage_service

logger = get_logger(__name__)


class ScreeningService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.resumes = ResumeRepository(session)
        self.jobs = JobDescriptionRepository(session)
        self.candidates = CandidateRepository(session)
        self.analyses = AnalysisRepository(session)
        self.ats_reports = ATSReportRepository(session)
        self.rankings = RankingRepository(session)
        self.feedback = FeedbackRepository(session)
        self.skills = SkillRepository(session)
        self.audit = AuditLogRepository(session)
        self.job_service = JobService(session)
        self.storage = get_storage_service()

    async def analyze_pair(
        self,
        resume_id: UUID,
        job_id: UUID,
        user: User,
        *,
        generate_ai_feedback: bool = True,
    ) -> dict[str, Any]:
        resume = await self.resumes.get_active(resume_id)
        if not resume or (resume.uploaded_by != user.id and user.role != "admin"):
            raise NotFoundError("Resume not found")
        if resume.parse_status != "completed" or not resume.parsed_data:
            raise ValidationError("Resume must be parsed before analysis")

        job = await self.job_service.get_job(job_id, user)
        parsed = resume.parsed_data or {}
        candidate = None
        if resume.candidate_id:
            candidate = await self.candidates.get_profile(resume.candidate_id)

        resume_skills = list(
            dict.fromkeys(
                (parsed.get("skills") or [])
                + (parsed.get("technical_skills") or [])
                + (parsed.get("soft_skills") or [])
            )
        )

        education = parsed.get("education") or (
            [
                {
                    "institution": e.institution,
                    "degree": e.degree,
                    "field_of_study": e.field_of_study,
                    "cgpa": e.cgpa,
                }
                for e in (candidate.education if candidate else [])
            ]
        )
        projects = parsed.get("projects") or (
            [
                {
                    "name": p.name,
                    "description": p.description,
                    "technologies": p.technologies,
                }
                for p in (candidate.projects if candidate else [])
            ]
        )
        certifications = parsed.get("certifications") or (
            [{"name": c.name, "issuing_organization": c.issuing_organization} for c in (candidate.certifications if candidate else [])]
        )

        # First pass ATS without semantic
        ats_partial = calculate_ats_scores(
            resume_text=resume.raw_text or "",
            resume_skills=resume_skills,
            candidate_years=parsed.get("total_experience_years")
            or (candidate.total_experience_years if candidate else None),
            education=education,
            projects=projects,
            certifications=certifications,
            jd_required_skills=job.required_skills or [],
            jd_preferred_skills=job.preferred_skills or [],
            jd_min_years=job.min_experience_years,
            jd_max_years=job.max_experience_years,
            jd_education=job.education_requirement,
            jd_keywords=job.keywords or [],
            jd_technologies=job.technologies or [],
            jd_certifications=job.certifications or [],
        )

        match = match_resume_to_job(
            resume_text=resume.raw_text or "",
            jd_text=job.raw_text,
            resume_skills=resume_skills,
            required_skills=job.required_skills or [],
            preferred_skills=job.preferred_skills or [],
            ats_result=ats_partial,
            candidate_years=parsed.get("total_experience_years"),
        )

        # Recompute ATS with semantic similarity
        ats = calculate_ats_scores(
            resume_text=resume.raw_text or "",
            resume_skills=resume_skills,
            candidate_years=parsed.get("total_experience_years")
            or (candidate.total_experience_years if candidate else None),
            education=education,
            projects=projects,
            certifications=certifications,
            jd_required_skills=job.required_skills or [],
            jd_preferred_skills=job.preferred_skills or [],
            jd_min_years=job.min_experience_years,
            jd_max_years=job.max_experience_years,
            jd_education=job.education_requirement,
            jd_keywords=job.keywords or [],
            jd_technologies=job.technologies or [],
            jd_certifications=job.certifications or [],
            semantic_similarity=match.get("semantic_similarity"),
        )

        analysis = await self.analyses.get_by_resume_and_job(resume_id, job_id)
        if analysis is None:
            analysis = ResumeAnalysis(
                resume_id=resume_id,
                job_description_id=job_id,
                match_percentage=match["match_percentage"],
                matched_skills=match["matched_skills"],
                missing_skills=match["missing_skills"],
                additional_skills=match["additional_skills"],
                strengths=match["strengths"],
                weaknesses=match["weaknesses"],
                hiring_recommendation=match["hiring_recommendation"],
                semantic_similarity=match["semantic_similarity"],
                ai_confidence=match["ai_confidence"],
                analysis_details=match.get("analysis_details"),
                status="completed",
            )
            analysis = await self.analyses.create(analysis)
        else:
            for key, value in match.items():
                if key == "analysis_details":
                    analysis.analysis_details = value
                elif hasattr(analysis, key):
                    setattr(analysis, key, value)
            analysis.status = "completed"
            analysis = await self.analyses.save(analysis)

        ats_report = await self.ats_reports.get_by_resume_and_job(resume_id, job_id)
        if ats_report is None:
            ats_report = ATSReport(
                resume_id=resume_id,
                job_description_id=job_id,
                overall_score=ats["overall_score"],
                skill_match_score=ats["skill_match_score"],
                experience_match_score=ats["experience_match_score"],
                education_match_score=ats["education_match_score"],
                keyword_match_score=ats["keyword_match_score"],
                project_match_score=ats["project_match_score"],
                certification_match_score=ats["certification_match_score"],
                score_explanations=ats["score_explanations"],
                details={"match_percentage": match["match_percentage"]},
            )
            ats_report = await self.ats_reports.create(ats_report)
        else:
            for key in (
                "overall_score",
                "skill_match_score",
                "experience_match_score",
                "education_match_score",
                "keyword_match_score",
                "project_match_score",
                "certification_match_score",
                "score_explanations",
            ):
                setattr(ats_report, key, ats[key])
            ats_report = await self.ats_reports.save(ats_report)

        feedback_entity = None
        if generate_ai_feedback and resume.candidate_id:
            fb = generate_feedback(
                resume_text=resume.raw_text or "",
                jd_text=job.raw_text,
                candidate_name=(candidate.full_name if candidate else parsed.get("full_name") or "Candidate"),
                match_data=match,
                ats_data=ats,
            )
            feedback_entity = RecruiterFeedback(
                candidate_id=resume.candidate_id,
                job_description_id=job_id,
                resume_summary=fb.get("resume_summary"),
                candidate_summary=fb.get("candidate_summary"),
                strengths=fb.get("strengths"),
                weaknesses=fb.get("weaknesses"),
                missing_skills=fb.get("missing_skills"),
                suggested_improvements=fb.get("suggested_improvements"),
                suggested_certifications=fb.get("suggested_certifications"),
                suggested_courses=fb.get("suggested_courses"),
                career_roadmap=fb.get("career_roadmap"),
                interview_readiness=fb.get("interview_readiness"),
                hiring_recommendation=fb.get("hiring_recommendation"),
                full_report=fb.get("full_report"),
            )
            feedback_entity = await self.feedback.create(feedback_entity)

        await self.audit.log(
            action="screening.analyze",
            resource_type="resume_analysis",
            user_id=user.id,
            resource_id=str(analysis.id),
            details={"resume_id": str(resume_id), "job_id": str(job_id)},
        )

        return {
            "analysis": analysis,
            "ats_report": ats_report,
            "feedback": feedback_entity,
        }

    async def rank_for_job(
        self,
        job_id: UUID,
        user: User,
        *,
        limit: int = 100,
    ) -> Sequence[CandidateRanking]:
        job = await self.job_service.get_job(job_id, user)
        # Ensure analyses exist for parsed resumes
        resumes = await self.resumes.list_parsed_for_user(user.id)
        for resume in resumes:
            existing = await self.analyses.get_by_resume_and_job(resume.id, job_id)
            if existing is None:
                try:
                    await self.analyze_pair(resume.id, job_id, user, generate_ai_feedback=False)
                except Exception as exc:
                    logger.warning("rank_analyze_skip", resume_id=str(resume.id), error=str(exc))

        analyses = await self.analyses.list_for_job(job_id)
        entries: list[dict[str, Any]] = []
        for analysis in analyses:
            resume = await self.resumes.get_active(analysis.resume_id)
            if not resume or not resume.candidate_id:
                continue
            ats = await self.ats_reports.get_by_resume_and_job(analysis.resume_id, job_id)
            if not ats:
                continue
            entries.append({
                "candidate_id": resume.candidate_id,
                "ats_score": ats.overall_score,
                "skill_match": ats.skill_match_score,
                "experience_score": ats.experience_match_score,
                "education_score": ats.education_match_score,
                "certification_score": ats.certification_match_score,
                "project_score": ats.project_match_score,
                "ai_confidence": analysis.ai_confidence or 0.5,
            })

        # Dedupe by candidate keeping highest composite precursor (ats)
        by_candidate: dict[UUID, dict[str, Any]] = {}
        for entry in entries:
            cid = entry["candidate_id"]
            if cid not in by_candidate or entry["ats_score"] > by_candidate[cid]["ats_score"]:
                by_candidate[cid] = entry

        ranked = rank_candidates(list(by_candidate.values()))[:limit]
        await self.rankings.delete_for_job(job_id)

        created: list[CandidateRanking] = []
        for item in ranked:
            entity = CandidateRanking(
                candidate_id=item["candidate_id"],
                job_description_id=job.id,
                rank=item["rank"],
                composite_score=item["composite_score"],
                ats_score=item["ats_score"],
                skill_match=item["skill_match"],
                experience_score=item["experience_score"],
                education_score=item["education_score"],
                certification_score=item["certification_score"],
                project_score=item["project_score"],
                ai_confidence=item["ai_confidence"],
                score_breakdown=item.get("score_breakdown"),
            )
            created.append(await self.rankings.create(entity))

        await self.audit.log(
            action="screening.rank",
            resource_type="job_description",
            user_id=user.id,
            resource_id=str(job_id),
            details={"count": len(created)},
        )
        return await self.rankings.list_for_job(job_id, limit=limit)

    async def get_ats_report(self, report_id: UUID, user: User) -> ATSReport:
        report = await self.ats_reports.get_by_id(report_id)
        if not report:
            raise NotFoundError("ATS report not found")
        await self.job_service.get_job(report.job_description_id, user)
        return report

    async def get_analysis(self, analysis_id: UUID, user: User) -> ResumeAnalysis:
        analysis = await self.analyses.get_by_id(analysis_id)
        if not analysis:
            raise NotFoundError("Analysis not found")
        await self.job_service.get_job(analysis.job_description_id, user)
        return analysis

    async def create_feedback(
        self,
        candidate_id: UUID,
        user: User,
        *,
        job_id: Optional[UUID] = None,
        resume_id: Optional[UUID] = None,
    ) -> RecruiterFeedback:
        candidate = await self.candidates.get_profile(candidate_id)
        if not candidate:
            raise NotFoundError("Candidate not found")

        resume = None
        if resume_id:
            resume = await self.resumes.get_active(resume_id)
        elif candidate.resumes:
            resume = candidate.resumes[0]

        job = None
        match_data: dict[str, Any] = {}
        ats_data: dict[str, Any] = {"overall_score": 0}
        jd_text = None

        if job_id and resume:
            result = await self.analyze_pair(resume.id, job_id, user, generate_ai_feedback=False)
            match_data = {
                "match_percentage": result["analysis"].match_percentage,
                "matched_skills": result["analysis"].matched_skills,
                "missing_skills": result["analysis"].missing_skills,
                "strengths": result["analysis"].strengths,
                "weaknesses": result["analysis"].weaknesses,
                "hiring_recommendation": result["analysis"].hiring_recommendation,
            }
            ats_data = {
                "overall_score": result["ats_report"].overall_score,
            }
            job = await self.job_service.get_job(job_id, user)
            jd_text = job.raw_text

        fb = generate_feedback(
            resume_text=(resume.raw_text if resume else candidate.summary) or "",
            jd_text=jd_text,
            candidate_name=candidate.full_name,
            match_data=match_data or {
                "match_percentage": 0,
                "matched_skills": [],
                "missing_skills": [],
                "strengths": [],
                "weaknesses": [],
                "hiring_recommendation": "maybe",
            },
            ats_data=ats_data,
        )
        entity = RecruiterFeedback(
            candidate_id=candidate_id,
            job_description_id=job_id,
            resume_summary=fb.get("resume_summary"),
            candidate_summary=fb.get("candidate_summary"),
            strengths=fb.get("strengths"),
            weaknesses=fb.get("weaknesses"),
            missing_skills=fb.get("missing_skills"),
            suggested_improvements=fb.get("suggested_improvements"),
            suggested_certifications=fb.get("suggested_certifications"),
            suggested_courses=fb.get("suggested_courses"),
            career_roadmap=fb.get("career_roadmap"),
            interview_readiness=fb.get("interview_readiness"),
            hiring_recommendation=fb.get("hiring_recommendation"),
            full_report=fb.get("full_report"),
        )
        return await self.feedback.create(entity)

    async def analytics(self, user: User) -> dict[str, Any]:
        from app.db.models.job_description import JobDescription

        total_candidates = await self.candidates.count(
            Candidate.created_by == user.id
        )
        total_resumes = await self.resumes.count_for_user(user.id)
        total_jobs = await self.jobs.count_for_recruiter(user.id)
        total_analyses = await self.analyses.count()
        avg_ats = await self.ats_reports.average_overall()
        top_skills = await self.skills.top_skills(15)

        # Hiring recommendation distribution
        result = await self.session.execute(
            select(ResumeAnalysis.hiring_recommendation, func.count())
            .group_by(ResumeAnalysis.hiring_recommendation)
        )
        hiring = {row[0]: row[1] for row in result.all()}

        status_result = await self.session.execute(
            select(Resume.parse_status, func.count())
            .where(Resume.uploaded_by == user.id, Resume.is_deleted.is_(False))
            .group_by(Resume.parse_status)
        )
        resumes_by_status = {row[0]: row[1] for row in status_result.all()}

        return {
            "total_candidates": total_candidates,
            "total_resumes": total_resumes,
            "total_jobs": total_jobs,
            "total_analyses": total_analyses,
            "average_ats_score": round(avg_ats, 2),
            "top_skills": top_skills,
            "hiring_recommendations": hiring,
            "resumes_by_status": resumes_by_status,
        }

    async def export_rankings(
        self,
        job_id: UUID,
        user: User,
        *,
        export_format: str = "csv",
    ) -> tuple[bytes, str, str]:
        job = await self.job_service.get_job(job_id, user)
        rankings = await self.rankings.list_for_job(job_id, limit=5000)
        if not rankings:
            rankings = await self.rank_for_job(job_id, user, limit=5000)

        rows = []
        for r in rankings:
            rows.append({
                "rank": r.rank,
                "candidate_name": r.candidate.full_name if r.candidate else "",
                "candidate_email": r.candidate.email if r.candidate else "",
                "composite_score": r.composite_score,
                "ats_score": r.ats_score,
                "skill_match": r.skill_match,
                "experience_score": r.experience_score,
                "education_score": r.education_score,
                "certification_score": r.certification_score,
                "project_score": r.project_score,
                "ai_confidence": r.ai_confidence,
            })

        if export_format == "pdf":
            data = rankings_to_pdf(rows, job_title=job.title)
            filename = f"rankings_{job_id}.pdf"
            media = "application/pdf"
        else:
            data = rankings_to_csv(rows)
            filename = f"rankings_{job_id}.csv"
            media = "text/csv"

        await self.storage.save_export(data, filename)
        return data, filename, media

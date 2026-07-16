"""ORM models package — import all models for Alembic metadata discovery."""

from app.db.models.user import User, RefreshToken, PasswordResetToken
from app.db.models.candidate import Candidate
from app.db.models.resume import Resume
from app.db.models.job_description import JobDescription
from app.db.models.skill import Skill, ResumeSkill, JobSkill
from app.db.models.experience import CandidateExperience
from app.db.models.education import CandidateEducation
from app.db.models.certification import Certification
from app.db.models.project import Project
from app.db.models.analysis import ResumeAnalysis, ATSReport, CandidateRanking, RecruiterFeedback
from app.db.models.audit import AuditLog
from app.db.models.resume_revision import ResumeRevision

__all__ = [
    "User",
    "RefreshToken",
    "PasswordResetToken",
    "Candidate",
    "Resume",
    "JobDescription",
    "Skill",
    "ResumeSkill",
    "JobSkill",
    "CandidateExperience",
    "CandidateEducation",
    "Certification",
    "Project",
    "ResumeAnalysis",
    "ATSReport",
    "CandidateRanking",
    "RecruiterFeedback",
    "AuditLog",
    "ResumeRevision",
]

"""Candidate schemas."""

from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class ExperienceResponse(ORMModel):
    id: UUID
    company_name: str
    job_title: str
    location: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: bool
    is_internship: bool
    description: Optional[str] = None
    achievements: Optional[str] = None


class EducationResponse(ORMModel):
    id: UUID
    institution: str
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    cgpa: Optional[float] = None


class CertificationResponse(ORMModel):
    id: UUID
    name: str
    issuing_organization: Optional[str] = None
    issue_date: Optional[date] = None
    expiry_date: Optional[date] = None


class ProjectResponse(ORMModel):
    id: UUID
    name: str
    description: Optional[str] = None
    technologies: Optional[List[str]] = None
    url: Optional[str] = None


class CandidateSkillResponse(BaseModel):
    name: str
    category: str
    is_technical: bool
    proficiency: Optional[str] = None


class CandidateListItem(ORMModel):
    id: UUID
    full_name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    current_title: Optional[str] = None
    total_experience_years: Optional[float] = None
    location: Optional[str] = None
    created_at: datetime


class CandidateProfileResponse(ORMModel):
    id: UUID
    full_name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: Optional[float] = None
    current_title: Optional[str] = None
    location: Optional[str] = None
    languages: Optional[str] = None
    experiences: List[ExperienceResponse] = []
    education: List[EducationResponse] = []
    certifications: List[CertificationResponse] = []
    projects: List[ProjectResponse] = []
    skills: List[CandidateSkillResponse] = []
    created_at: datetime


class CandidateFilterParams(BaseModel):
    search: Optional[str] = None
    min_experience: Optional[float] = None
    max_experience: Optional[float] = None
    skills: Optional[str] = None
    location: Optional[str] = None
    sort_by: str = "created_at"
    sort_order: str = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

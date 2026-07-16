"""Job description schemas."""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class JobCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    company: Optional[str] = Field(default=None, max_length=255)
    raw_text: str = Field(min_length=50)
    location: Optional[str] = None
    employment_type: Optional[str] = None
    openings: int = Field(default=1, ge=1)


class JobUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    company: Optional[str] = None
    raw_text: Optional[str] = Field(default=None, min_length=50)
    location: Optional[str] = None
    employment_type: Optional[str] = None
    status: Optional[str] = None
    openings: Optional[int] = Field(default=None, ge=1)


class JobResponse(ORMModel):
    id: UUID
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    seniority_level: Optional[str] = None
    industry: Optional[str] = None
    min_experience_years: Optional[float] = None
    max_experience_years: Optional[float] = None
    education_requirement: Optional[str] = None
    responsibilities: Optional[str] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    certifications: Optional[List[str]] = None
    technologies: Optional[List[str]] = None
    tools: Optional[List[str]] = None
    status: str
    openings: int
    parsed_data: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class JobListItem(ORMModel):
    id: UUID
    title: str
    company: Optional[str] = None
    seniority_level: Optional[str] = None
    status: str
    openings: int
    created_at: datetime

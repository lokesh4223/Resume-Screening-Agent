"""Resume-related schemas."""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ResumeUploadResponse(ORMModel):
    id: UUID
    original_filename: str
    content_type: str
    file_size: int
    file_hash: str
    parse_status: str
    is_duplicate: bool
    candidate_id: Optional[UUID] = None
    created_at: datetime


class ResumeResponse(ORMModel):
    id: UUID
    candidate_id: Optional[UUID] = None
    original_filename: str
    content_type: str
    file_size: int
    file_hash: str
    parse_status: str
    parse_error: Optional[str] = None
    is_duplicate: bool
    parsed_data: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class ResumeListResponse(ORMModel):
    id: UUID
    original_filename: str
    parse_status: str
    candidate_id: Optional[UUID] = None
    is_duplicate: bool
    file_size: int
    created_at: datetime


class ResumeParseRequest(BaseModel):
    force: bool = False


class BulkUploadResponse(BaseModel):
    uploaded: List[ResumeUploadResponse]
    duplicates: List[ResumeUploadResponse]
    errors: List[dict[str, Any]]

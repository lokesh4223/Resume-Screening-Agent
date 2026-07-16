"""Job description API endpoints."""

from math import ceil
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.dependencies import CurrentUser, DbSession
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.job import JobCreateRequest, JobListItem, JobResponse, JobUpdateRequest
from app.services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["Job Descriptions"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobCreateRequest, db: DbSession, user: CurrentUser
) -> JobResponse:
    service = JobService(db)
    job = await service.create(payload, user)
    return JobResponse.model_validate(job)


@router.get("", response_model=PaginatedResponse[JobListItem])
async def list_jobs(
    db: DbSession,
    user: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
) -> PaginatedResponse[JobListItem]:
    service = JobService(db)
    items, total = await service.list_jobs(
        user, status=status_filter, page=page, page_size=page_size
    )
    return PaginatedResponse(
        items=[JobListItem.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, ceil(total / page_size)),
    )


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: UUID, db: DbSession, user: CurrentUser) -> JobResponse:
    service = JobService(db)
    job = await service.get_job(job_id, user)
    return JobResponse.model_validate(job)


@router.post("/{job_id}/analyze", response_model=JobResponse)
async def analyze_job(job_id: UUID, db: DbSession, user: CurrentUser) -> JobResponse:
    service = JobService(db)
    job = await service.analyze(job_id, user)
    return JobResponse.model_validate(job)


@router.patch("/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: UUID, payload: JobUpdateRequest, db: DbSession, user: CurrentUser
) -> JobResponse:
    service = JobService(db)
    job = await service.update(job_id, payload, user)
    return JobResponse.model_validate(job)


@router.delete("/{job_id}", response_model=MessageResponse)
async def delete_job(job_id: UUID, db: DbSession, user: CurrentUser) -> MessageResponse:
    service = JobService(db)
    await service.delete(job_id, user)
    return MessageResponse(message="Job description archived")

"""Resume API endpoints."""

from math import ceil
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, File, Query, UploadFile, status
from fastapi.responses import Response

from app.dependencies import CurrentUser, DbSession
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.resume import (
    BulkUploadResponse,
    ResumeListResponse,
    ResumeParseRequest,
    ResumeResponse,
    ResumeUploadResponse,
)
from app.services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    db: DbSession,
    user: CurrentUser,
    file: UploadFile = File(...),
) -> ResumeUploadResponse:
    service = ResumeService(db)
    resume = await service.upload(file, user, parse_now=True)
    return ResumeUploadResponse.model_validate(resume)


@router.post("/upload/bulk", response_model=BulkUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resumes_bulk(
    db: DbSession,
    user: CurrentUser,
    files: list[UploadFile] = File(...),
) -> BulkUploadResponse:
    service = ResumeService(db)
    result = await service.upload_many(files, user)
    return BulkUploadResponse(
        uploaded=[ResumeUploadResponse.model_validate(r) for r in result["uploaded"]],
        duplicates=[ResumeUploadResponse.model_validate(r) for r in result["duplicates"]],
        errors=result["errors"],
    )


@router.get("", response_model=PaginatedResponse[ResumeListResponse])
async def list_resumes(
    db: DbSession,
    user: CurrentUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    parse_status: Optional[str] = None,
) -> PaginatedResponse[ResumeListResponse]:
    service = ResumeService(db)
    items, total = await service.list_resumes(
        user, page=page, page_size=page_size, parse_status=parse_status
    )
    return PaginatedResponse(
        items=[ResumeListResponse.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, ceil(total / page_size)),
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(resume_id: UUID, db: DbSession, user: CurrentUser) -> ResumeResponse:
    service = ResumeService(db)
    resume = await service.get_resume(resume_id, user)
    return ResumeResponse.model_validate(resume)


@router.post("/{resume_id}/parse", response_model=ResumeResponse)
async def parse_resume(
    resume_id: UUID,
    db: DbSession,
    user: CurrentUser,
    payload: ResumeParseRequest | None = None,
) -> ResumeResponse:
    service = ResumeService(db)
    force = payload.force if payload else False
    resume = await service.parse_resume(resume_id, user, force=force)
    return ResumeResponse.model_validate(resume)


@router.get("/{resume_id}/preview")
async def preview_resume(resume_id: UUID, db: DbSession, user: CurrentUser) -> dict:
    service = ResumeService(db)
    text = await service.preview_text(resume_id, user)
    return {"resume_id": str(resume_id), "text": text}


@router.get("/{resume_id}/download")
async def download_resume(resume_id: UUID, db: DbSession, user: CurrentUser) -> Response:
    service = ResumeService(db)
    data, filename, content_type = await service.download(resume_id, user)
    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete("/{resume_id}", response_model=MessageResponse)
async def delete_resume(resume_id: UUID, db: DbSession, user: CurrentUser) -> MessageResponse:
    service = ResumeService(db)
    await service.delete_resume(resume_id, user)
    return MessageResponse(message="Resume deleted")

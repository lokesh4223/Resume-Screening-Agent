"""Resume fix / improvement API endpoints."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query, status
from fastapi.responses import Response

from app.core.exceptions import AIServiceError

from app.dependencies import CurrentUser, DbSession
from app.schemas.common import MessageResponse
from app.schemas.resume_fix import (
    FixResumeRequest,
    FixResumeResponse,
    OptimizeResumeRequest,
    ResumeComparisonData,
    ResumeRevisionListItem,
    ResumeRevisionResponse,
)
from app.services.resume_fix_service import ResumeFixService

router = APIRouter(prefix="/resumes", tags=["Resume Fix"])


@router.post("/{resume_id}/fix", response_model=FixResumeResponse, status_code=status.HTTP_201_CREATED)
async def fix_resume(
    resume_id: UUID,
    payload: FixResumeRequest,
    db: DbSession,
    user: CurrentUser,
) -> FixResumeResponse:
    service = ResumeFixService(db)
    result = await service.fix_resume(resume_id, payload.job_description_id, user)
    return FixResumeResponse(
        revision=ResumeRevisionResponse.model_validate(result["revision"]),
        comparison=ResumeComparisonData.model_validate(result["comparison"]),
    )


@router.post("/optimize-resume", response_model=FixResumeResponse, status_code=status.HTTP_201_CREATED)
async def optimize_resume(
    payload: OptimizeResumeRequest,
    db: DbSession,
    user: CurrentUser,
) -> FixResumeResponse:
    service = ResumeFixService(db)
    try:
        result = await service.optimize_with_gemini(payload.resume_id, payload.job_description_id, user)
    except Exception as exc:
        raise AIServiceError(str(exc)) from exc
    return FixResumeResponse(
        revision=ResumeRevisionResponse.model_validate(result["revision"]),
        comparison=ResumeComparisonData.model_validate(result["comparison"]),
    )


@router.get("/{resume_id}/revisions", response_model=list[ResumeRevisionListItem])
async def list_resume_revisions(
    resume_id: UUID,
    db: DbSession,
    user: CurrentUser,
) -> list[ResumeRevisionListItem]:
    service = ResumeFixService(db)
    items = await service.list_revisions(resume_id, user)
    return [ResumeRevisionListItem.model_validate(i) for i in items]


@router.get("/revisions/{revision_id}", response_model=ResumeRevisionResponse)
async def get_resume_revision(
    revision_id: UUID,
    db: DbSession,
    user: CurrentUser,
) -> ResumeRevisionResponse:
    service = ResumeFixService(db)
    revision = await service.get_revision(revision_id, user)
    return ResumeRevisionResponse.model_validate(revision)


@router.get("/revisions/{revision_id}/download")
async def download_resume_revision(
    revision_id: UUID,
    db: DbSession,
    user: CurrentUser,
    format: Literal["txt", "pdf", "docx"] = Query("pdf", alias="format"),
) -> Response:
    service = ResumeFixService(db)
    data, filename, content_type = await service.download_revision(revision_id, user, format)
    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/revisions/{revision_id}/default", response_model=MessageResponse)
async def set_default_revision(
    revision_id: UUID,
    db: DbSession,
    user: CurrentUser,
) -> MessageResponse:
    service = ResumeFixService(db)
    await service.set_default(revision_id, user)
    return MessageResponse(message="Default resume version updated")

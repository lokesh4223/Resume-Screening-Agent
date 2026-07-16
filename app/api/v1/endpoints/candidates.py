"""Candidate dashboard API endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession
from app.schemas.candidate import CandidateFilterParams, CandidateListItem, CandidateProfileResponse
from app.schemas.common import PaginatedResponse
from app.services.candidate_service import CandidateService

router = APIRouter(prefix="/candidates", tags=["Candidates"])


@router.get("", response_model=PaginatedResponse[CandidateListItem])
async def list_candidates(
    db: DbSession,
    user: CurrentUser,
    params: CandidateFilterParams = Depends(),
) -> PaginatedResponse[CandidateListItem]:
    service = CandidateService(db)
    items, total, pages = await service.list_candidates(user, params)
    return PaginatedResponse(
        items=[CandidateListItem.model_validate(i) for i in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
        pages=pages,
    )


@router.get("/{candidate_id}", response_model=CandidateProfileResponse)
async def get_candidate(
    candidate_id: UUID, db: DbSession, user: CurrentUser
) -> CandidateProfileResponse:
    service = CandidateService(db)
    return await service.get_profile(candidate_id, user)

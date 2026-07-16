"""Screening, ATS, ranking, feedback, and report endpoints."""

from uuid import UUID

from fastapi import APIRouter, status
from fastapi.responses import Response

from app.dependencies import CurrentUser, DbSession
from app.schemas.analysis import (
    AnalyzeRequest,
    AnalyticsResponse,
    ATSReportResponse,
    BulkAnalyzeRequest,
    ExportRequest,
    FeedbackRequest,
    FeedbackResponse,
    MatchAnalysisResponse,
    RankingItemResponse,
    RankRequest,
    TaskStatusResponse,
)
from app.services.screening_service import ScreeningService

router = APIRouter(tags=["Screening & Analysis"])


@router.post("/analyze", response_model=dict, status_code=status.HTTP_200_OK)
async def analyze_resume_vs_job(
    payload: AnalyzeRequest, db: DbSession, user: CurrentUser
) -> dict:
    service = ScreeningService(db)
    result = await service.analyze_pair(
        payload.resume_id,
        payload.job_description_id,
        user,
        generate_ai_feedback=payload.generate_feedback,
    )
    return {
        "analysis": MatchAnalysisResponse.model_validate(result["analysis"]),
        "ats_report": ATSReportResponse.model_validate(result["ats_report"]),
        "feedback": FeedbackResponse.model_validate(result["feedback"])
        if result.get("feedback")
        else None,
    }


@router.post("/analyze/async", response_model=TaskStatusResponse)
async def analyze_async(payload: AnalyzeRequest, user: CurrentUser) -> TaskStatusResponse:
    from app.workers.tasks.screening import analyze_resume_task

    task = analyze_resume_task.delay(
        str(payload.resume_id),
        str(payload.job_description_id),
        str(user.id),
        payload.generate_feedback,
    )
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.post("/analyze/bulk", response_model=TaskStatusResponse)
async def analyze_bulk(payload: BulkAnalyzeRequest, user: CurrentUser) -> TaskStatusResponse:
    from app.workers.tasks.screening import bulk_analyze_task

    resume_ids = [str(r) for r in payload.resume_ids] if payload.resume_ids else None
    task = bulk_analyze_task.delay(
        str(payload.job_description_id),
        str(user.id),
        resume_ids,
        payload.generate_feedback,
    )
    return TaskStatusResponse(task_id=task.id, status="queued")


@router.get("/ats/{report_id}", response_model=ATSReportResponse)
async def get_ats_report(report_id: UUID, db: DbSession, user: CurrentUser) -> ATSReportResponse:
    service = ScreeningService(db)
    report = await service.get_ats_report(report_id, user)
    return ATSReportResponse.model_validate(report)


@router.get("/analyses/{analysis_id}", response_model=MatchAnalysisResponse)
async def get_analysis(
    analysis_id: UUID, db: DbSession, user: CurrentUser
) -> MatchAnalysisResponse:
    service = ScreeningService(db)
    analysis = await service.get_analysis(analysis_id, user)
    return MatchAnalysisResponse.model_validate(analysis)


@router.post("/rank", response_model=list[RankingItemResponse])
async def rank_candidates(
    payload: RankRequest, db: DbSession, user: CurrentUser
) -> list[RankingItemResponse]:
    service = ScreeningService(db)
    rankings = await service.rank_for_job(payload.job_description_id, user, limit=payload.limit)
    items: list[RankingItemResponse] = []
    for r in rankings:
        item = RankingItemResponse.model_validate(r)
        if r.candidate:
            item.candidate_name = r.candidate.full_name
            item.candidate_email = r.candidate.email
        items.append(item)
    return items


@router.get("/rank/{job_id}", response_model=list[RankingItemResponse])
async def get_rankings(
    job_id: UUID, db: DbSession, user: CurrentUser, limit: int = 100
) -> list[RankingItemResponse]:
    service = ScreeningService(db)
    from app.repositories.analysis import RankingRepository

    rankings = await RankingRepository(db).list_for_job(job_id, limit=limit)
    # authorize via job ownership
    await service.job_service.get_job(job_id, user)
    items: list[RankingItemResponse] = []
    for r in rankings:
        item = RankingItemResponse.model_validate(r)
        if r.candidate:
            item.candidate_name = r.candidate.full_name
            item.candidate_email = r.candidate.email
        items.append(item)
    return items


@router.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def generate_feedback_endpoint(
    payload: FeedbackRequest, db: DbSession, user: CurrentUser
) -> FeedbackResponse:
    service = ScreeningService(db)
    fb = await service.create_feedback(
        payload.candidate_id,
        user,
        job_id=payload.job_description_id,
        resume_id=payload.resume_id,
    )
    return FeedbackResponse.model_validate(fb)


@router.get("/feedback/{candidate_id}", response_model=FeedbackResponse)
async def get_feedback(
    candidate_id: UUID,
    db: DbSession,
    user: CurrentUser,
    job_id: UUID | None = None,
) -> FeedbackResponse:
    from app.repositories.analysis import FeedbackRepository

    service = ScreeningService(db)
    # ensure candidate accessible
    from app.services.candidate_service import CandidateService

    await CandidateService(db).get_profile(candidate_id, user)
    fb = await FeedbackRepository(db).get_latest(candidate_id, job_id)
    if not fb:
        fb = await service.create_feedback(candidate_id, user, job_id=job_id)
    return FeedbackResponse.model_validate(fb)


@router.get("/analytics/dashboard", response_model=AnalyticsResponse)
async def analytics_dashboard(db: DbSession, user: CurrentUser) -> AnalyticsResponse:
    service = ScreeningService(db)
    data = await service.analytics(user)
    return AnalyticsResponse(**data)


@router.post("/export")
async def export_results(payload: ExportRequest, db: DbSession, user: CurrentUser) -> Response:
    service = ScreeningService(db)
    data, filename, media = await service.export_rankings(
        payload.job_description_id, user, export_format=payload.format
    )
    return Response(
        content=data,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str) -> TaskStatusResponse:
    from app.workers.celery_app import celery_app

    result = celery_app.AsyncResult(task_id)
    payload = None
    if result.successful():
        payload = result.result
    elif result.failed():
        payload = {"error": str(result.result)}
    return TaskStatusResponse(task_id=task_id, status=result.status, result=payload)

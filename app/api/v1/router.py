"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, candidates, jobs, resume_fix, resumes, screening

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(resumes.router)
api_router.include_router(resume_fix.router)
api_router.include_router(jobs.router)
api_router.include_router(candidates.router)
api_router.include_router(screening.router)

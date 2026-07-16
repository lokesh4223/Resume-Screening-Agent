"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import ORJSONResponse

from app import __version__
from app.api.v1.router import api_router
from app.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import setup_middleware
from app.core.rate_limit import limiter, setup_rate_limiting
from app.schemas.common import HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    # Ensure local storage directories exist
    if settings.storage_backend == "local":
        from pathlib import Path

        root = Path(settings.local_storage_path)
        (root / "resumes").mkdir(parents=True, exist_ok=True)
        (root / "exports").mkdir(parents=True, exist_ok=True)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "Production-ready AI Resume Screening Agent. "
            "Upload resumes, analyze job descriptions, compute ATS scores, "
            "rank candidates, and generate recruiter feedback."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    setup_middleware(app)
    setup_rate_limiting(app)
    register_exception_handlers(app)
    app.state.limiter = limiter

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health(_: Request) -> HealthResponse:
        return HealthResponse(
            status="ok",
            version=__version__,
            environment=settings.app_env,
            timestamp=datetime.now(timezone.utc),
        )

    @app.get("/", tags=["Health"])
    async def root() -> dict:
        return {
            "name": settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()

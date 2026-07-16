"""Custom application exceptions and handlers."""

from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger

logger = get_logger(__name__)


class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "app_error",
        details: Optional[Any] = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found", details: Any = None) -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "not_found", details)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Unauthorized", details: Any = None) -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "unauthorized", details)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Forbidden", details: Any = None) -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "forbidden", details)


class ConflictError(AppException):
    def __init__(self, message: str = "Conflict", details: Any = None) -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "conflict", details)


class ValidationError(AppException):
    def __init__(self, message: str = "Validation error", details: Any = None) -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_ENTITY, "validation_error", details)


class FileValidationError(AppException):
    def __init__(self, message: str = "Invalid file", details: Any = None) -> None:
        super().__init__(message, status.HTTP_400_BAD_REQUEST, "file_validation_error", details)


class AIServiceError(AppException):
    def __init__(self, message: str = "AI service error", details: Any = None) -> None:
        super().__init__(message, status.HTTP_502_BAD_GATEWAY, "ai_service_error", details)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers."""

    @app.exception_handler(AppException)
    async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
        logger.warning("app_exception", code=exc.code, message=exc.message, details=exc.details)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": "http_error",
                    "message": exc.detail,
                    "details": None,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = []
        for err in exc.errors():
            clean = {k: v for k, v in err.items() if k != "ctx"}
            ctx = err.get("ctx")
            if isinstance(ctx, dict) and "error" in ctx:
                clean["ctx"] = {"error": str(ctx["error"])}
            elif ctx is not None:
                clean["ctx"] = {k: str(v) for k, v in ctx.items()}
            details.append(clean)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed",
                    "details": details,
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", error=str(exc))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "An unexpected error occurred",
                    "details": None,
                }
            },
        )

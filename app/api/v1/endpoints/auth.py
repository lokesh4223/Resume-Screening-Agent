"""Authentication API endpoints."""

from fastapi import APIRouter, Request, status

from app.core.rate_limit import limiter
from app.dependencies import CurrentUser, DbSession, client_ip
from app.schemas.auth import UserResponse
from app.schemas.common import MessageResponse
from app.schemas.user import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
async def register(request: Request, payload: RegisterRequest, db: DbSession) -> UserResponse:
    service = AuthService(db)
    user = await service.register(payload, ip=client_ip(request))
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("20/minute")
async def login(request: Request, payload: LoginRequest, db: DbSession) -> TokenResponse:
    service = AuthService(db)
    return await service.login(
        payload,
        ip=client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("30/minute")
async def refresh(request: Request, payload: RefreshRequest, db: DbSession) -> TokenResponse:
    service = AuthService(db)
    return await service.refresh(payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: LogoutRequest,
    db: DbSession,
    user: CurrentUser,
) -> MessageResponse:
    service = AuthService(db)
    await service.logout(payload.refresh_token, user.id)
    return MessageResponse(message="Logged out successfully")


@router.post("/forgot-password", response_model=MessageResponse)
@limiter.limit("5/minute")
async def forgot_password(
    request: Request, payload: ForgotPasswordRequest, db: DbSession
) -> MessageResponse:
    service = AuthService(db)
    token = await service.forgot_password(payload.email)
    # In production, email the token. For API usability we return a hint when configured for dev.
    detail = None
    if token:
        from app.config import get_settings

        if get_settings().debug:
            detail = f"Reset token (dev only): {token}"
    return MessageResponse(
        message="If the email exists, a password reset link has been sent.",
        detail=detail,
    )


@router.post("/reset-password", response_model=MessageResponse)
@limiter.limit("5/minute")
async def reset_password(
    request: Request, payload: ResetPasswordRequest, db: DbSession
) -> MessageResponse:
    service = AuthService(db)
    await service.reset_password(payload)
    return MessageResponse(message="Password has been reset successfully")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    payload: ChangePasswordRequest,
    db: DbSession,
    user: CurrentUser,
) -> MessageResponse:
    service = AuthService(db)
    await service.change_password(user, payload)
    return MessageResponse(message="Password changed successfully")


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)

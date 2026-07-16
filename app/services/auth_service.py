"""Authentication service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from jose import jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import (
    UserRole,
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.models.user import PasswordResetToken, RefreshToken, User
from app.repositories.analysis import AuditLogRepository
from app.repositories.user import (
    PasswordResetTokenRepository,
    RefreshTokenRepository,
    UserRepository,
)
from app.schemas.user import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
)


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.refresh_tokens = RefreshTokenRepository(session)
        self.reset_tokens = PasswordResetTokenRepository(session)
        self.audit = AuditLogRepository(session)
        self.settings = get_settings()

    async def register(self, payload: RegisterRequest, *, ip: Optional[str] = None) -> User:
        if await self.users.email_exists(payload.email):
            raise ConflictError("Email already registered")

        user = User(
            email=payload.email.lower(),
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
            company=payload.company,
            phone=payload.phone,
            role=UserRole.RECRUITER.value,
            is_active=True,
            is_verified=True,
        )
        user = await self.users.create(user)
        await self.audit.log(
            action="user.register",
            resource_type="user",
            user_id=user.id,
            resource_id=str(user.id),
            ip_address=ip,
        )
        return user

    async def login(
        self,
        payload: LoginRequest,
        *,
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        user = await self.users.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password")
        if not user.is_active:
            raise ForbiddenError("Account is deactivated")

        tokens = await self._issue_tokens(user, ip=ip, user_agent=user_agent)
        user.last_login_at = datetime.now(timezone.utc)
        await self.users.save(user)
        await self.audit.log(
            action="user.login",
            resource_type="user",
            user_id=user.id,
            resource_id=str(user.id),
            ip_address=ip,
            user_agent=user_agent,
        )
        return tokens

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token, expected_type="refresh")
        jti = payload.get("jti")
        stored = await self.refresh_tokens.get_by_jti(jti)
        if not stored or stored.revoked:
            raise UnauthorizedError("Refresh token revoked or unknown")
        if stored.expires_at < datetime.now(timezone.utc):
            raise UnauthorizedError("Refresh token expired")

        user = await self.users.get_by_id(UUID(payload["sub"]))
        if not user or not user.is_active:
            raise UnauthorizedError("User not found or inactive")

        await self.refresh_tokens.revoke(jti)
        return await self._issue_tokens(user)

    async def logout(self, refresh_token: Optional[str], user_id: UUID) -> None:
        if refresh_token:
            try:
                payload = decode_token(refresh_token, expected_type="refresh")
                await self.refresh_tokens.revoke(payload["jti"])
            except UnauthorizedError:
                pass
        else:
            await self.refresh_tokens.revoke_all_for_user(user_id)
        await self.audit.log(
            action="user.logout",
            resource_type="user",
            user_id=user_id,
            resource_id=str(user_id),
        )

    async def forgot_password(self, email: str) -> str:
        """Create reset token. Returns token string (in production, email it)."""
        user = await self.users.get_by_email(email)
        # Always return success-shaped response to avoid email enumeration;
        # if user missing, return a dummy marker.
        if not user:
            return ""

        token = create_password_reset_token(str(user.id))
        payload = decode_token(token, expected_type="password_reset")
        entity = PasswordResetToken(
            user_id=user.id,
            token_jti=payload["jti"],
            expires_at=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
            used=False,
        )
        await self.reset_tokens.create(entity)
        await self.audit.log(
            action="user.forgot_password",
            resource_type="user",
            user_id=user.id,
            resource_id=str(user.id),
        )
        return token

    async def reset_password(self, payload: ResetPasswordRequest) -> None:
        token_payload = decode_token(payload.token, expected_type="password_reset")
        stored = await self.reset_tokens.get_valid(token_payload["jti"])
        if not stored:
            raise UnauthorizedError("Invalid or expired reset token")

        user = await self.users.get_by_id(UUID(token_payload["sub"]))
        if not user:
            raise NotFoundError("User not found")

        user.hashed_password = hash_password(payload.new_password)
        stored.used = True
        await self.users.save(user)
        await self.reset_tokens.save(stored)
        await self.refresh_tokens.revoke_all_for_user(user.id)

    async def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        if not verify_password(payload.current_password, user.hashed_password):
            raise UnauthorizedError("Current password is incorrect")
        user.hashed_password = hash_password(payload.new_password)
        await self.users.save(user)
        await self.refresh_tokens.revoke_all_for_user(user.id)

    async def _issue_tokens(
        self,
        user: User,
        *,
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> TokenResponse:
        access = create_access_token(str(user.id), user.role)
        refresh = create_refresh_token(str(user.id), user.role)
        refresh_payload = jwt.get_unverified_claims(refresh)
        entity = RefreshToken(
            user_id=user.id,
            token_jti=refresh_payload["jti"],
            expires_at=datetime.fromtimestamp(refresh_payload["exp"], tz=timezone.utc),
            revoked=False,
            ip_address=ip,
            user_agent=user_agent,
        )
        await self.refresh_tokens.create(entity)
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=self.settings.access_token_expire_minutes * 60,
        )

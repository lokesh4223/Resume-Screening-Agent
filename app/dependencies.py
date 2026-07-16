"""FastAPI dependency injection helpers."""

from typing import Annotated, Optional
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import UserRole, decode_token
from app.db.models.user import User
from app.db.session import get_db
from app.repositories.user import UserRepository

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Authentication required")
    payload = decode_token(credentials.credentials, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token subject")
    repo = UserRepository(db)
    user = await repo.get_by_id(UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedError("User not found or inactive")
    return user


async def get_current_active_user(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    if not user.is_active:
        raise ForbiddenError("Account deactivated")
    return user


def require_roles(*roles: UserRole):
    allowed = {r.value for r in roles}

    async def _checker(user: Annotated[User, Depends(get_current_active_user)]) -> User:
        if user.role not in allowed and user.role != UserRole.ADMIN.value:
            raise ForbiddenError("Insufficient permissions")
        return user

    return _checker


RequireRecruiter = Annotated[
    User, Depends(require_roles(UserRole.RECRUITER, UserRole.ADMIN))
]
RequireAdmin = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
CurrentUser = Annotated[User, Depends(get_current_active_user)]
DbSession = Annotated[AsyncSession, Depends(get_db)]


def client_ip(request: Request) -> Optional[str]:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None

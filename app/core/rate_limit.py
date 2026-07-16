"""Rate limiting setup using SlowAPI."""

from fastapi import FastAPI, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings


def get_limiter() -> Limiter:
    settings = get_settings()
    storage = settings.redis_url
    if settings.app_env.lower() in {"test", "testing"}:
        storage = "memory://"
    return Limiter(
        key_func=get_remote_address,
        default_limits=[f"{settings.rate_limit_per_minute}/minute"],
        storage_uri=storage,
    )


limiter = get_limiter()


def setup_rate_limiting(app: FastAPI) -> None:
    """Attach rate limiter to the application."""
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def rate_limit_dependency(request: Request) -> None:
    """No-op placeholder used where explicit limits are applied via decorator."""
    return None

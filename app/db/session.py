"""Async and sync database session management."""

from collections.abc import AsyncGenerator, Generator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings

settings = get_settings()

_async_kwargs: dict = {"echo": settings.debug, "pool_pre_ping": True}
_sync_kwargs: dict = {"echo": settings.debug, "pool_pre_ping": True}

if settings.database_url.startswith("sqlite"):
    _async_kwargs.update({"poolclass": StaticPool, "connect_args": {"check_same_thread": False}})
    _sync_kwargs.update({"connect_args": {"check_same_thread": False}})
else:
    _async_kwargs.update({"pool_size": 10, "max_overflow": 20})

async_engine = create_async_engine(settings.database_url, **_async_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

sync_engine = create_engine(settings.database_url_sync, **_sync_kwargs)

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_sync_db() -> Generator[Session, None, None]:
    """Yield a sync session for Celery workers."""
    session = SyncSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

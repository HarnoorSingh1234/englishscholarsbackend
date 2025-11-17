"""Database engine configuration and session helpers."""

import logging
from typing import AsyncGenerator, Generator, Optional

from config import get_settings
from models import Base
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (AsyncEngine, AsyncSession,
                                    create_async_engine)
from sqlalchemy.orm import Session, sessionmaker

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


def _build_async_url(database_url: str) -> str:
    """Return an asyncpg-compatible connection string."""

    if database_url.startswith("postgresql+asyncpg://"):
        async_url = database_url
    elif database_url.startswith("postgresql://"):
        async_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif database_url.startswith("postgres://"):
        async_url = database_url.replace("postgres://", "postgresql+asyncpg://", 1)
    else:
        async_url = f"postgresql+asyncpg://{database_url.split('://')[-1]}"
    return async_url


def _build_sync_url(database_url: str) -> str:
    """Return a psycopg2-compatible connection string."""

    if database_url.startswith("postgresql://"):
        return database_url
    if database_url.startswith("postgresql+asyncpg://"):
        return database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql://", 1)
    return f"postgresql://{database_url.split('://')[-1]}"


if settings.database_url:
    logger.info("Creating synchronous SQLAlchemy engine")
    SYNC_ENGINE: Optional[Engine] = create_engine(
        _build_sync_url(settings.database_url),
        pool_pre_ping=True,
        future=True,
    )
    logger.info("Synchronous engine ready")

    logger.info("Creating asynchronous SQLAlchemy engine")
    ASYNC_ENGINE: Optional[AsyncEngine] = create_async_engine(
        _build_async_url(settings.database_url),
        pool_pre_ping=True,
        connect_args={"prepared_statement_cache_size": 0},
        future=True,
    )
    logger.info("Asynchronous engine ready")

    SyncSessionLocal = sessionmaker(
        bind=SYNC_ENGINE,
        autocommit=False,
        autoflush=False,
        class_=Session,
    )

    AsyncSessionLocal = sessionmaker(
        bind=ASYNC_ENGINE,
        expire_on_commit=False,
        class_=AsyncSession,
    )
else:
    logger.error(
        "DATABASE_URL is not configured; database engines cannot be initialized"
    )
    SYNC_ENGINE = None
    ASYNC_ENGINE = None
    SyncSessionLocal = None
    AsyncSessionLocal = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async SQLAlchemy session for FastAPI dependencies."""

    if AsyncSessionLocal is None:
        raise RuntimeError("Async database session is not configured")
    async with AsyncSessionLocal() as session:
        yield session


def get_sync_db() -> Generator[Session, None, None]:
    """Yield a sync SQLAlchemy session for scripts and migrations."""

    if SyncSessionLocal is None:
        raise RuntimeError("Sync database session is not configured")
    session = SyncSessionLocal()
    try:
        yield session
    finally:
        session.close()


async def init_db() -> None:
    """Create database schema using the async engine."""

    if ASYNC_ENGINE is None:
        raise RuntimeError("Async engine is not configured")
    async with ASYNC_ENGINE.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    logger.info("Database schema initialized")


def get_sync_engine() -> Engine:
    """Return the synchronous SQLAlchemy engine for Alembic migrations."""

    if SYNC_ENGINE is None:
        raise RuntimeError("Sync engine is not configured")
    return SYNC_ENGINE

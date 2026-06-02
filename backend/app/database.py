from contextlib import asynccontextmanager, contextmanager
from typing import AsyncIterator, Iterator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    pass


sync_engine = create_engine(
    settings.db_url_sync,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    future=True,
)
SyncSessionLocal = sessionmaker(bind=sync_engine, autoflush=False, expire_on_commit=False)

async_engine = create_async_engine(
    settings.db_url_async,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    future=True,
)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine, expire_on_commit=False, class_=AsyncSession
)


@contextmanager
def get_sync_session() -> Iterator[Session]:
    s = SyncSessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


@asynccontextmanager
async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as s:
        try:
            yield s
            await s.commit()
        except Exception:
            await s.rollback()
            raise


# FastAPI dependency
async def db_session() -> AsyncIterator[AsyncSession]:
    async with AsyncSessionLocal() as s:
        yield s

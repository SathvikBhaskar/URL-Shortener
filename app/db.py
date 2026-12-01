from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.config import settings


def _with_driver(url: str, driver: str) -> str:
    """Return the DSN with an explicit driver.

    SQLAlchemy's default DBAPI for "postgresql://" moved from psycopg2 to
    psycopg (v3) in 2.1, so relying on the default makes the app depend on
    whichever SQLAlchemy happens to be installed. Naming the driver keeps it
    working across versions.
    """
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+%s://" % driver, 1)
    return url


# Async engine for the API (non-blocking), sync engine for table creation and
# the worker process.
ASYNC_DATABASE_URL = _with_driver(settings.DATABASE_URL, "asyncpg")
SYNC_DATABASE_URL = _with_driver(settings.DATABASE_URL, "psycopg2")

async_engine = create_async_engine(ASYNC_DATABASE_URL, pool_size=20, max_overflow=10)
AsyncSessionLocal = async_sessionmaker(bind=async_engine, expire_on_commit=False)

sync_engine = create_engine(SYNC_DATABASE_URL, pool_pre_ping=True, pool_size=20, max_overflow=10)
SyncSessionLocal = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)

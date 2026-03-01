from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.config import settings

# Async engine for API (non-blocking)
ASYNC_DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
async_engine = create_async_engine(ASYNC_DATABASE_URL, pool_size=20, max_overflow=10)
AsyncSessionLocal = async_sessionmaker(bind=async_engine, expire_on_commit=False)

# Sync engine for table creation and worker (separate process)
sync_engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, pool_size=20, max_overflow=10)
SyncSessionLocal = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)

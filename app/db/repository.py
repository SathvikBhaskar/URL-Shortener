import asyncpg
from typing import Optional, List
from datetime import datetime
from app.core.config import settings

class Repository:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None

    async def connect(self):
        self.pool = await asyncpg.create_pool(dsn=settings.DATABASE_URL)

    async def disconnect(self):
        if self.pool:
            await self.pool.close()

    async def save_url(self, id: int, short_code: str, original_url: str):
        query = "INSERT INTO urls (id, short_code, original_url) VALUES ($1, $2, $3)"
        async with self.pool.acquire() as conn:
            await conn.execute(query, id, short_code, original_url)

    async def get_url_by_code(self, short_code: str) -> Optional[dict]:
        query = "SELECT original_url FROM urls WHERE short_code = $1"
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(query, short_code)
            return dict(row) if row else None

    async def check_alias_exists(self, alias: str) -> bool:
        query = "SELECT 1 FROM urls WHERE short_code = $1"
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(query, alias)
            return row is not None

repository = Repository()

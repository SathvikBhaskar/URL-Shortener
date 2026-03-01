import redis.asyncio as redis
from typing import Optional
from app.core.config import settings

class RedisClient:
    def __init__(self):
        self.client: Optional[redis.Redis] = None

    async def connect(self):
        self.client = redis.from_url(settings.REDIS_URL, decode_responses=True)

    async def disconnect(self):
        if self.client:
            await self.client.close()

    async def get_url(self, short_code: str) -> Optional[str]:
        if not self.client:
            return None
        try:
            return await self.client.get(f"url:{short_code}")
        except Exception:
            # Log failure but don't break flow (FR-10 fallback)
            return None

    async def set_url(self, short_code: str, original_url: str):
        if not self.client:
            return
        try:
            await self.client.setex(
                f"url:{short_code}", 
                settings.CACHE_EXPIRATION, 
                original_url
            )
        except Exception:
            pass

redis_client = RedisClient()

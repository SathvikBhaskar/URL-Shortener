from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl
from typing import Optional
import asyncpg

from app.core.snowflake import SnowflakeGenerator
from app.core.base62 import encode
from app.core.config import settings
from app.db.repository import repository
from app.cache.redis_client import redis_client
from app.events.kafka_producer import kafka_manager

router = APIRouter()
snowflake = SnowflakeGenerator(machine_id=settings.INSTANCE_ID)

class ShortenRequest(BaseModel):
    url: HttpUrl

class CustomAliasRequest(BaseModel):
    url: HttpUrl
    alias: str

@router.post("/shorten")
async def shorten_url(payload: ShortenRequest):
    id = snowflake.generate()
    short_code = encode(id)
    
    await repository.save_url(id, short_code, str(payload.url))
    # Pre-cache for performance (optional but helpful for high read)
    await redis_client.set_url(short_code, str(payload.url))
    
    return {"short_code": short_code, "short_url": f"short.ly/{short_code}"}

@router.post("/custom")
async def create_custom_alias(payload: CustomAliasRequest):
    # FR-5: Enforce uniqueness
    if await repository.check_alias_exists(payload.alias):
        raise HTTPException(status_code=409, detail="Alias already in use")
    
    # Use a fixed high ID for custom aliases or similar strategy if needed for schema consistency
    # Here we just use snowflake for the primary key
    id = snowflake.generate()
    try:
        await repository.save_url(id, payload.alias, str(payload.url))
    except asyncpg.UniqueViolationError:
        raise HTTPException(status_code=409, detail="Alias already in use")
    
    await redis_client.set_url(payload.alias, str(payload.url))
    return {"short_code": payload.alias, "short_url": f"short.ly/{payload.alias}"}

@router.get("/{short_code}")
async def redirect_url(short_code: str, request: Request):
    # FR-7: Check Redis first
    original_url = await redis_client.get_url(short_code)
    
    if not original_url:
        # Cache miss, check DB
        url_data = await repository.get_url_by_code(short_code)
        if not url_data:
            raise HTTPException(status_code=404, detail="URL not found")
        
        original_url = url_data["original_url"]
        # Update cache
        await redis_client.set_url(short_code, original_url)
    
    # FR-8 & FR-9: Publish click event asynchronously (non-blocking)
    await kafka_manager.publish_click(
        short_code=short_code,
        ip=request.client.host if request.client else "unknown",
        ua=request.headers.get("user-agent", "unknown")
    )
    
    # FR-6: HTTP 302 Redirect
    return RedirectResponse(url=original_url, status_code=302)

import time
import re
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import sync_engine, AsyncSessionLocal
from app.models import Base, URL
from app.schemas import ShortenRequest
from app.id_generator import Snowflake
from app.base62 import encode
from app.config import settings
from app.analytics import analytics_producer
from app.cache import redis_client

app = FastAPI()
snowflake = Snowflake(machine_id=settings.INSTANCE_ID if hasattr(settings, 'INSTANCE_ID') else 1)

# Short code validation
SHORT_CODE_PATTERN = re.compile(r"^[a-zA-Z0-9]{1,12}$")


def create_tables():
    retries = 5
    while retries > 0:
        try:
            Base.metadata.create_all(bind=sync_engine)
            return
        except OperationalError:
            retries -= 1
            print(f"Database not ready. Retrying... ({retries} retries left)")
            time.sleep(2)
    Base.metadata.create_all(bind=sync_engine)


@app.on_event("startup")
async def startup():
    create_tables()
    await analytics_producer.start()


@app.on_event("shutdown")
async def shutdown():
    await analytics_producer.stop()


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/{short_code}")
async def redirect(
    short_code: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    # Step 0: Validation
    if not SHORT_CODE_PATTERN.match(short_code):
        raise HTTPException(status_code=400, detail="Invalid short code format")

    # Step 1: Check cache (ASYNC — no event loop blocking)
    try:
        cached_url = await redis_client.get(short_code)
        if cached_url:
            await analytics_producer.log_click(short_code, cached_url)
            return RedirectResponse(cached_url, status_code=302)
    except Exception as e:
        print(f"Cache error: {e}")

    # Step 2: Fetch from DB (ASYNC — no event loop blocking)
    result = await db.execute(select(URL).where(URL.short_code == short_code))
    url_entry = result.scalar_one_or_none()

    if not url_entry:
        raise HTTPException(status_code=404, detail="Short URL not found")

    # Step 3: Cache it (TTL: 1 hour) (ASYNC)
    try:
        await redis_client.setex(short_code, 3600, url_entry.original_url)
    except Exception as e:
        print(f"Failed to set cache: {e}")

    # Step 4: Async Analytics
    await analytics_producer.log_click(short_code, url_entry.original_url)

    return RedirectResponse(url_entry.original_url, status_code=302)


@app.post("/api/shorten")
async def shorten(request: ShortenRequest, db: AsyncSession = Depends(get_db)):
    try:
        new_id = snowflake.generate()
        short_code = encode(new_id)

        new_url = URL(
            id=new_id,
            short_code=short_code,
            original_url=str(request.url)
        )

        db.add(new_url)
        await db.flush()
        await db.commit()

        return {
            "short_code": short_code,
            "short_url": f"{settings.BASE_URL}/{short_code}"
        }

    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=500, detail="Collision detected")
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


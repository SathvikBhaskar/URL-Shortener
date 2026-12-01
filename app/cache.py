import redis.asyncio as aioredis
from app.config import settings

# redis-py caps its default pool at 100 connections and raises MaxConnectionsError
# ("Too many connections") past it. Under a load test that cap turned into a burst of
# cache errors: the redirect fell through to PostgreSQL for what was really a cache hit,
# so the database absorbed load Redis was about to serve in microseconds.
#
# The pool is now sized explicitly, and callers that arrive while every connection is
# busy wait for one instead of failing. A single GET is sub-millisecond, so a brief wait
# costs far less than a fallback query.
REDIS_MAX_CONNECTIONS = 500

redis_pool = aioredis.BlockingConnectionPool(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    decode_responses=True,
    max_connections=REDIS_MAX_CONNECTIONS,
    timeout=5,
    socket_timeout=2,
    socket_connect_timeout=2,
    health_check_interval=30,
)

redis_client = aioredis.Redis(connection_pool=redis_pool)

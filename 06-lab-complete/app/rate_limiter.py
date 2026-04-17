import time

from fastapi import HTTPException
from redis import Redis

from .config import settings


def check_rate_limit(redis_client: Redis, user_id: str) -> None:
    now = time.time()
    key = f"rate_limit:{user_id}"
    window_start = now - 60

    pipeline = redis_client.pipeline()
    pipeline.zremrangebyscore(key, 0, window_start)
    pipeline.zcard(key)
    _, request_count = pipeline.execute()

    if int(request_count) >= settings.rate_limit_per_minute:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {settings.rate_limit_per_minute} req/min",
        )

    pipeline = redis_client.pipeline()
    pipeline.zadd(key, {f"{now}": now})
    pipeline.expire(key, 61)
    pipeline.execute()

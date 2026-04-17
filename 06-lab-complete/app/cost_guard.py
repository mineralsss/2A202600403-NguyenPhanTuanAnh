from datetime import datetime, timezone

from fastapi import HTTPException
from redis import Redis

from .config import settings


def current_month_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def estimated_cost_usd(question: str, answer: str) -> float:
    chars = len(question) + len(answer)
    return max(chars / 4000 * 0.02, 0.001)


def check_budget(redis_client: Redis, user_id: str) -> None:
    spent_raw = redis_client.get(f"budget:{user_id}:{current_month_key()}")
    spent = float(spent_raw or 0.0)
    if spent >= settings.monthly_budget_usd:
        raise HTTPException(status_code=402, detail="Monthly budget exceeded")


def record_cost(redis_client: Redis, user_id: str, amount_usd: float) -> float:
    key = f"budget:{user_id}:{current_month_key()}"
    new_total = redis_client.incrbyfloat(key, amount_usd)
    redis_client.expire(key, 3456000)
    return float(new_total)

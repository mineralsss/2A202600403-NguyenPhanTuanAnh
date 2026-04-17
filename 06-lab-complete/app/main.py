import json
import logging
import signal
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from redis import Redis
from redis.exceptions import RedisError

from .auth import verify_api_key
from .config import settings
from .cost_guard import check_budget, estimated_cost_usd, record_cost
from .rate_limiter import check_rate_limit


STARTED_AT = time.time()
READY = False
SHUTTING_DOWN = False
redis_client = Redis.from_url(settings.redis_url, decode_responses=True)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "event"):
            payload["event"] = record.event
        return json.dumps(payload)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
root_logger = logging.getLogger()
root_logger.handlers = [handler]
root_logger.setLevel(settings.log_level.upper())
logger = logging.getLogger("agent")


def log_event(event: str, **fields: Any) -> None:
    logger.info(json.dumps({"event": event, **fields}))


def make_answer(question: str, history: list[dict[str, str]]) -> str:
    if not history:
        return f"Answer: {question}"
    last_turns = history[-4:]
    history_lines = " | ".join(f"{item['role']}: {item['content']}" for item in last_turns)
    return f"Answer: {question} | context: {history_lines}"


def history_key(user_id: str) -> str:
    return f"conversation:{user_id}"


def read_history(user_id: str) -> list[dict[str, str]]:
    items = redis_client.lrange(history_key(user_id), 0, settings.max_history_messages - 1)
    return [json.loads(item) for item in reversed(items)]


def append_message(user_id: str, role: str, content: str) -> None:
    key = history_key(user_id)
    message = json.dumps(
        {
            "role": role,
            "content": content,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
    )
    pipeline = redis_client.pipeline()
    pipeline.lpush(key, message)
    pipeline.ltrim(key, 0, settings.max_history_messages - 1)
    pipeline.expire(key, settings.conversation_ttl_seconds)
    pipeline.execute()


def check_redis_ready() -> None:
    try:
        redis_client.ping()
    except RedisError as exc:
        raise HTTPException(status_code=503, detail="Redis unavailable") from exc


def handle_sigterm(signum: int, _frame: Any) -> None:
    global SHUTTING_DOWN, READY
    SHUTTING_DOWN = True
    READY = False
    log_event("signal", signal="SIGTERM", signum=signum)


signal.signal(signal.SIGTERM, handle_sigterm)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global READY
    log_event("startup", app=settings.app_name, environment=settings.environment)
    check_redis_ready()
    READY = True
    try:
        yield
    finally:
        READY = False
        redis_client.close()
        log_event("shutdown")


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.time()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round((time.time() - started) * 1000, 2)
        log_event("request_failed", method=request.method, path=request.url.path, duration_ms=duration_ms)
        raise
    duration_ms = round((time.time() - started) * 1000, 2)
    log_event(
        "request",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
    )
    return response


class AskRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=100)
    question: str = Field(..., min_length=1, max_length=2000)


class AskResponse(BaseModel):
    user_id: str
    answer: str
    history_length: int
    monthly_spend_usd: float


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "uptime_seconds": round(time.time() - STARTED_AT, 2),
        "version": settings.app_version,
    }


@app.get("/ready")
def ready() -> dict[str, Any]:
    if SHUTTING_DOWN:
        raise HTTPException(status_code=503, detail="Shutting down")
    if not READY:
        raise HTTPException(status_code=503, detail="Not ready")
    check_redis_ready()
    return {"status": "ready"}


@app.post("/ask", response_model=AskResponse)
def ask(
    payload: AskRequest,
    _api_key: str = Depends(verify_api_key),
):
    check_redis_ready()
    check_rate_limit(redis_client, payload.user_id)
    check_budget(redis_client, payload.user_id)

    history = read_history(payload.user_id)
    answer = make_answer(payload.question, history)

    append_message(payload.user_id, "user", payload.question)
    append_message(payload.user_id, "assistant", answer)

    monthly_spend_usd = record_cost(
        redis_client,
        payload.user_id,
        estimated_cost_usd(payload.question, answer),
    )

    return AskResponse(
        user_id=payload.user_id,
        answer=answer,
        history_length=len(history) + 2,
        monthly_spend_usd=round(monthly_spend_usd, 4),
    )

from fastapi import APIRouter
import logging
from src.core.db_settings import engine
from src.core.redis_settings import get_redis
import asyncio
from sqlalchemy import text
from fastapi import HTTPException
from src.api.docs import error_responses


router = APIRouter(tags=["Health"])
logger = logging.getLogger(__name__)


@router.get(
    "/health",
    summary="Проверка живости сервиса",
    description="Легкая проверка, что приложение запущено и отвечает на запросы.",
)
async def health():
    logger.info("health check requested")
    return {"status": "ok"}


@router.get(
    "/ready",
    summary="Проверка готовности сервиса",
    description="Проверяет доступность зависимостей (PostgreSQL и Redis).",
    responses=error_responses(503),
)
async def ready():
    logger.info("ready check requested")
    checks = {"database": "failed", "redis": "failed"}

    try:
        async with engine.connect() as conn:
            await asyncio.wait_for(conn.execute(text("SELECT 1")), timeout=1.0)

            checks["database"] = "ok"
    except TimeoutError:
        pass

    try:
        redis = get_redis()
        await asyncio.wait_for(redis.ping(), timeout=1.0)
        checks["redis"] = "ok"
    except Exception:
        pass

    if all(value == "ok" for value in checks.values()):
        logger.info("ready check success checks=%s", checks)
        return {"status": "ready", "checks": checks}

    logger.info("ready check failed checks=%s", checks)
    raise HTTPException(status_code=503)

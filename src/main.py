import logging
from fastapi import FastAPI, HTTPException
from src.api.health import router as health_router
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from contextlib import asynccontextmanager
from src.core.redis_settings import init_redis
from src.api.auth import router as auth_router
from src.core.db_settings import asyncSessionLocal
from src.core.seed_data import create_seed_data
from fastapi.middleware.cors import CORSMiddleware
from src.core.errors.error_utils import AppError
from src.core.errors.error_handler import http_exception_handler, request_validation_exception_handler, unhandled_exception_handler, integrity_error_handler, app_error_handler
from src.api.user_actions import router as user_actions_router
from src.api.admin_actions import router as admin_actions_router
from src.api.menu import router as menu_router
from src.api.chats import router as chats_router
from src.api.websocket import router as websocket_router
from src.api.recommendations import router as recommendations_router
from src.api.photos import router as photos_router
from src.core.storage import ensure_bucket_and_policy
from src.core.logging import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application startup started")
    await init_redis()
    ensure_bucket_and_policy()
    async with asyncSessionLocal() as db:
        await create_seed_data(db)
    logger.info("Application startup completed")
    yield


app = FastAPI(
    lifespan=lifespan,
    root_path="/api",
    docs_url="/docs",
    openapi_url="/openapi.json",
    title="T-match",
    version="1.0.0",
    description=(
        "Backend-сервис для подбора пользователей на основе их поведенческих паттернов и истории транзакций.\n"
        "Использует векторизацию MCC-категорий и поиск похожих профилей, а также генерирует объяснение совпадения интересов с помощью локальной LLM."
    )
)


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(user_actions_router)
app.include_router(admin_actions_router)
app.include_router(menu_router)
app.include_router(chats_router)
app.include_router(websocket_router)
app.include_router(recommendations_router)
app.include_router(photos_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

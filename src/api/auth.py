import logging
from fastapi import APIRouter, status, Depends, Response, HTTPException
from src.api.schemas.user import UserRegister, RegisterOut, UserReturn
from src.api.docs import error_responses
from src.core.db_settings import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.models.models import UserModel
from src.core.access import create_jwt_token
from src.domain.ml_service import call_ml_add_embeddings

router = APIRouter(tags=["Authorization"])
logger = logging.getLogger(__name__)


@router.get(
    "/get_mocks",
    response_model=list[UserReturn],
    status_code=status.HTTP_200_OK,
    summary="Тестовый список пользователей",
    description="Возвращает первые 10 пользователей для отладки и smoke-проверок.",
)
async def get_mocks(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(UserModel).order_by(UserModel.t_id).limit(10)
    )

    users = result.scalars().all()

    return users


@router.post(
    "/login",
    status_code=status.HTTP_201_CREATED,
    response_model=RegisterOut | None,
    summary="Вход по `t_id`",
    description="Авторизует пользователя по идентификатору и возвращает JWT-токен.",
    responses=error_responses(403),
)
async def login(t_id: str, response: Response, db: AsyncSession = Depends(get_db)):
    logger.info("login requested t_id=%s", t_id)
    user = await db.execute(
        select(UserModel).where(UserModel.t_id == t_id)
    )

    result = user.scalar_one_or_none()

    if result is not None:
        if not result.is_active:
            logger.info("login forbidden inactive t_id=%s", t_id)
            raise HTTPException(status_code=403)
        jwt_token = create_jwt_token(result.t_id, result.role)
        response.headers["Authorization"] = f"Bearer {jwt_token}"
        logger.info("login success t_id=%s role=%s", result.t_id, result.role)

        return {
            "jwt_token": jwt_token,
            "user": UserReturn.model_validate(result),
        }


    logger.info("login user_not_found t_id=%s", t_id)
    return result


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=RegisterOut,
    summary="Регистрация пользователя",
    description="Создает нового пользователя и возвращает JWT-токен для дальнейшей работы с API.",
    responses=error_responses(409, 422),
)
async def register(data: UserRegister,
                   response: Response,
                   db: AsyncSession = Depends(get_db)):
    logger.info("register requested t_id=%s", data.t_id)

    user = UserModel(
        t_id=data.t_id,
        name=data.name,
        role=data.role.value if data.role else None,
        about=data.about,
        age=data.age,
        city=data.city,
        gender=data.gender,
        mcc=data.mcc,
    )

    db.add(user)
    await db.commit()

    await db.refresh(user)

    await call_ml_add_embeddings(user.t_id)

    jwt_token = create_jwt_token(user.t_id, user.role)
    response.headers["Authorization"] = f"Bearer {jwt_token}"
    logger.info("register success t_id=%s role=%s", user.t_id, user.role)

    result = RegisterOut(
        jwt_token=jwt_token,
        user=UserReturn.model_validate(user),
    )
    return result





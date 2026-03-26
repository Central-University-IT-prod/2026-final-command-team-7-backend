from fastapi import APIRouter, Depends, HTTPException, Query
import logging
import asyncio
import json
import random
from starlette import status
from src.api.schemas.actions import ActionReturn, ActionCreate, ReportReturn, ReportCreate
from src.api.docs import error_responses
from src.models.models import UserModel, ActionModel, ReportModel
from src.api.schemas.user import UserReturn, UserSafe, UserUpdate
from src.core.auth_utils import get_current_user
from src.api.schemas.config import JWTResult
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.db_settings import get_db
from sqlalchemy import select, and_, or_
from src.domain.ml_service import call_ml_explain, call_ml_ice_breakers, call_ml_top_categories

router = APIRouter(tags=["User Actions"])
logger = logging.getLogger(__name__)

MOCK_PURCHASE_CATEGORIES = [
    "Животные",
    "Сад и ферма",
    "Строй и ремонт",
    "Печать",
    "Саночистка",
    "Авиаперелёты",
    "Прокат авто",
    "Отели",
    "Суперсервисы",
    "Логистика",
    "Транспорт",
    "Морской транс",
    "Турсервисы",
    "Связь",
    "Коммуналка",
    "B2B снабж.",
    "Опт товары",
    "Дом и ремонт",
    "Маркетплейсы",
    "Продукты",
    "Авто и топливо",
    "Одежда",
    "Дом и техника",
    "Рестораны",
    "Аптеки и алко",
    "Секонд и лом.",
    "Спорт и хобби",
    "Директпрод",
    "Искусство",
    "Красота и мед",
    "Финансы",
    "Проживание",
    "Прачечные",
    "Личные услуги",
    "Налоги и кред",
    "Реклама и офис",
    "HR и IT услуги",
    "Автосервис",
    "Ремонт",
    "Развлечения",
    "Азартные игры",
    "Медицина",
    "Образование",
    "Юр. услуги",
    "Госуслуги",
    "Прочее"
]

@router.get("/profile/me", status_code=status.HTTP_200_OK, response_model=UserReturn,
            summary="Мой профиль",
            description=(
                    "Получение своего профиля"
            )
            )
async def get_my_profile(user: JWTResult = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):

    stmt = await db.execute(select(UserModel).where(UserModel.t_id == user.t_id))
    user = stmt.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=401)

    if not user.is_active:
        raise HTTPException(status_code=403)

    return UserReturn.model_validate(user)



@router.get(
    "/profile/purchase-categories",
    status_code=status.HTTP_200_OK,
    summary="Категории покупок",
    description="Возвращает категории покупок пользователя из ML-сервиса.",
    responses=error_responses(401, 403),
)
async def get_purchase_categories(
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=403)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    return random.sample(
        MOCK_PURCHASE_CATEGORIES,
        k=min(10, len(MOCK_PURCHASE_CATEGORIES)),
    )


@router.patch("/profile", response_model=UserReturn, status_code=status.HTTP_200_OK,
            summary="Обновить профиль",
            description=(
                    "Изменение своего профиля"))
async def update_profile(data: UserUpdate,
                         current_user: JWTResult = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    stmt = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))

    user = stmt.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)

    if not user.is_active:
        raise HTTPException(status_code=403)

    user.about = data.about
    user.gender = data.gender
    user.mcc = data.mcc

    await db.commit()
    await db.refresh(user)

    return UserReturn.model_validate(user)


@router.post("/profile/action", status_code=status.HTTP_201_CREATED, response_model=ActionReturn,
             summary="Действие над профилем",
             description="Действия с профилями других пользователей")
async def action(data: ActionCreate,
                      current_user: JWTResult = Depends(get_current_user),
                      db: AsyncSession = Depends(get_db)):
    logger.info(
        "profile_action requested actor=%s target=%s type=%s",
        current_user.t_id,
        data.target_id,
        data.type,
    )
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    if current_user.t_id == data.target_id:
        raise HTTPException(status_code=400,
                            detail={"code": "BAD_REQUEST", "message": "You cannot act on yourself"})

    relation = await db.execute(
        select(ActionModel).where(
            ActionModel.actor_id == current_user.t_id,
            ActionModel.target_id == data.target_id
        )
    )

    relation = relation.scalar_one_or_none()

    if not relation:
        like = ActionModel(
            actor_id=current_user.t_id,
            target_id=data.target_id,
            type=data.type,
        )

        db.add(like)
        await db.flush()
        res = ActionReturn.model_validate(like)
        logger.info("profile_action created actor=%s target=%s type=%s", current_user.t_id, data.target_id, data.type)
    else:
        relation.type = data.type
        await db.flush()
        res = ActionReturn.model_validate(relation)
        logger.info("profile_action updated actor=%s target=%s type=%s", current_user.t_id, data.target_id, data.type)

    await db.commit()
    return res


@router.post(
    "/profile/report",
    status_code=status.HTTP_201_CREATED,
    response_model=ReportReturn,
    summary="Отправить жалобу",
    description="Создает жалобу на пользователя.",
    responses=error_responses(400, 401, 403, 404, 409, 422),
)
async def report(data: ReportCreate,
                 current_user: JWTResult = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    logger.info(
        "profile_report requested actor=%s target=%s source_type=%s source_id=%s",
        current_user.t_id,
        data.target_id,
        data.source_type,
        data.source_id,
    )
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    if current_user.t_id == data.target_id:
        raise HTTPException(status_code=400,
                            detail={"code": "BAD_REQUEST", "message": "You cannot act on yourself"})

    user_report = ReportModel(
        actor_id=current_user.t_id,
        target_id=data.target_id,
        reason=data.reason,
        source_type=data.source_type,
        source_id=data.source_id,
        status="REVIEW"

    )

    db.add(user_report)
    await db.commit()
    await db.refresh(user_report)
    logger.info("profile_report created actor=%s target=%s report_id=%s", current_user.t_id, data.target_id, user_report.id)
    return ReportReturn.model_validate(user_report)


@router.post(
    "/profile/unblock/{target_id}",
    status_code=status.HTTP_200_OK,
    response_model=ActionReturn,
    summary="Разблокировать пользователя",
    description="Снимает блокировку с пользователя и меняет действие на LIKE.",
    responses=error_responses(400, 401, 403, 404, 422),
)
async def unblock_user(
    target_id: str,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info("profile_unblock requested actor=%s target=%s", current_user.t_id, target_id)
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    if current_user.t_id == target_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "You cannot unblock yourself"},
        )

    target = await db.execute(select(UserModel).where(UserModel.t_id == target_id))
    target = target.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404)
    if not target.is_active:
        raise HTTPException(status_code=403)

    relation = await db.execute(
        select(ActionModel).where(
            ActionModel.actor_id == current_user.t_id,
            ActionModel.target_id == target_id,
        )
    )
    relation = relation.scalar_one_or_none()

    if not relation or relation.type != "BLOCK":
        logger.info("profile_unblock failed_not_blocked actor=%s target=%s", current_user.t_id, target_id)
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "User is not blocked"},
        )

    relation.type = "LIKE"
    await db.commit()
    await db.refresh(relation)
    logger.info("profile_unblock success actor=%s target=%s", current_user.t_id, target_id)

    return ActionReturn.model_validate(relation)


@router.get(
    "/profile/certain/{t_id}",
    response_model=UserSafe,
    status_code=status.HTTP_200_OK,
    summary="Профиль пользователя",
    description="Возвращает безопасный профиль пользователя при наличии входящего лайка.",
    responses=error_responses(400, 401, 403, 404, 422),
)
async def get_profile(
    t_id: str,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info("profile_certain requested actor=%s target=%s", current_user.t_id, t_id)
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    if current_user.t_id == t_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "You cannot request yourself with this endpoint"},
        )

    target = await db.execute(select(UserModel).where(UserModel.t_id == t_id))
    target = target.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404)
    if not target.is_active:
        raise HTTPException(status_code=403)

    block_to_me = await db.scalar(
        select(ActionModel.id).where(
            ActionModel.type == "BLOCK",
            ActionModel.actor_id == t_id,
            ActionModel.target_id == current_user.t_id,
        )
    )

    if block_to_me:
        logger.info("profile_certain forbidden_block actor=%s target=%s", current_user.t_id, t_id)
        raise HTTPException(status_code=403)

    liked_me = await db.scalar(
        select(ActionModel.id).where(
            ActionModel.actor_id == t_id,
            ActionModel.target_id == current_user.t_id,
            ActionModel.type == "LIKE",
        )
    )
    if not liked_me:
        logger.info("profile_certain forbidden_not_liked actor=%s target=%s", current_user.t_id, t_id)
        raise HTTPException(
            status_code=403,
            detail={"code": "FORBIDDEN", "message": "Access allowed only for users who liked you"},
        )

    logger.info("profile_certain success actor=%s target=%s", current_user.t_id, t_id)
    return UserSafe.model_validate(target)


@router.post(
    "/explanation",
    status_code=status.HTTP_200_OK,
    summary="Объяснение рекомендации",
    description="Возвращает текстовое объяснение рекомендации для выбранного пользователя.",
    responses=error_responses(400, 401, 403, 404, 422, 503),
)
async def get_explanation(target_id: str,
                          current_user: JWTResult = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    logger.info("explanation requested actor=%s target=%s", current_user.t_id, target_id)
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    if current_user.t_id == target_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "You cannot act on yourself"},
        )

    target = await db.execute(select(UserModel).where(UserModel.t_id == target_id))
    target = target.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404)
    if not target.is_active:
        raise HTTPException(status_code=403)

    try:
        result = await asyncio.wait_for(
            call_ml_explain(current_user.t_id, target_id),
            timeout=60.0,
        )
    except asyncio.TimeoutError:
        result = None

    ml_result_received = result is not None
    print(result)

    if result is None:
        result = "Поверьте"
    elif isinstance(result, str):
        try:
            parsed = json.loads(result)
            if isinstance(parsed, dict):
                result = parsed.get("explanation", result)
            else:
                result = str(parsed)
        except json.JSONDecodeError:
            pass

    logger.info(
        "explanation result actor=%s target=%s ml_result_received=%s",
        current_user.t_id,
        target_id,
        ml_result_received,
    )
    return result


@router.post(
    "/ice_breakers",
    status_code=status.HTTP_200_OK,
    summary="Айс брейкеры",
    description="Айс брейкеры",
    responses=error_responses(400, 401, 403, 404, 422, 503),
)
async def get_ice_breakers(target_id: str,
                          current_user: JWTResult = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    logger.info("ice_breakers requested actor=%s target=%s", current_user.t_id, target_id)
    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    if current_user.t_id == target_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "You cannot act on yourself"},
        )

    target = await db.execute(select(UserModel).where(UserModel.t_id == target_id))
    target = target.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404)
    if not target.is_active:
        raise HTTPException(status_code=403)

    try:
        result = await asyncio.wait_for(
            call_ml_ice_breakers(current_user.t_id, target_id),
            timeout=60.0,
        )
    except asyncio.TimeoutError:
        result = None

    ml_result_received = result is not None
    print(result)
    for _ in range(2):
        if not isinstance(result, str):
            break
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            break

    logger.info(
        "ice_breakers result actor=%s target=%s ml_result_received=%s",
        current_user.t_id,
        target_id,
        ml_result_received,
    )
    return result


@router.post(
    "/about",
    status_code=status.HTTP_200_OK,
    summary="Айс брейкеры",
    description="Айс брейкеры",
    responses=error_responses(400, 401, 403, 404, 422, 503),
)
async def get_about(current_user: str):
    logger.info("about requested actor=%s", current_user)
    try:
        result = await asyncio.wait_for(
            call_ml_top_categories(current_user),
            timeout=60.0,
        )
    except asyncio.TimeoutError:
        result = None

    ml_result_received = result is not None
    print(result)
    for _ in range(2):
        if not isinstance(result, str):
            break
        try:
            result = json.loads(result)
        except json.JSONDecodeError:
            break

    logger.info(
        "about result actor=%s ml_result_received=%s",
        current_user,
        ml_result_received,
    )
    return result

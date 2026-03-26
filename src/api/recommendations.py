import logging
import json
from fastapi import APIRouter, Depends, HTTPException, status, Query
from src.api.docs import error_responses
from src.api.schemas.recommendations import UserPredict
from src.api.schemas.config import JWTResult
from src.core.db_settings import get_db
from src.core.auth_utils import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from sqlalchemy import select
from src.models.models import UserModel, ActionModel
from src.domain.ml_service import call_ml_recommendations, call_ml_explain

router = APIRouter(tags=["Recommendations"])
logger = logging.getLogger(__name__)

@router.get(
    "/recommendation",
    response_model=list[UserPredict],
    status_code=status.HTTP_200_OK,
    summary="Рекомендации пользователей",
    description="Возвращает список рекомендованных профилей с учетом фильтров и уже совершенных действий.",
    responses=error_responses(400, 401, 403, 404, 422),
)
async def get_recommendation(
    min_age: Optional[int] = Query(default=None, ge=18),
    max_age: Optional[int] = Query(default=None, ge=18),
    city: Optional[str] = Query(default=None),
    gender: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=20),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info(
        "recommendation requested by=%s min_age=%s max_age=%s city=%s gender=%s limit=%s offset=%s",
        current_user.t_id,
        min_age,
        max_age,
        city,
        gender,
        limit,
        offset,
    )
    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404, detail="Current user not found")

    if not cur.is_active:
        raise HTTPException(status_code=403, detail="Current user is inactive")

    if min_age is not None and max_age is not None and min_age > max_age:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "BAD_REQUEST",
                "message": "min_age cannot be greater than max_age"
            }
        )

    acted_targets_subquery = (
        select(ActionModel.target_id)
        .where(ActionModel.actor_id == current_user.t_id)
    )

    stmt = (
        select(UserModel)
        .where(
            UserModel.is_active.is_(True),
            UserModel.t_id != current_user.t_id,
            UserModel.t_id.not_in(acted_targets_subquery),
        )
    )

    if min_age is not None:
        stmt = stmt.where(UserModel.age >= min_age)

    if max_age is not None:
        stmt = stmt.where(UserModel.age <= max_age)

    if city is not None:
        stmt = stmt.where(UserModel.city == city)

    if gender is not None:
        stmt = stmt.where(UserModel.gender == gender)

    stmt = stmt.limit(limit).offset(offset)

    users = await db.scalars(stmt)
    users = users.all()

    user_ids = [user.t_id for user in users]

    users_res = await call_ml_recommendations(current_user.t_id, user_ids, 20)

    print(f"RES: {users_res}")

    users_by_id = {user.t_id: user for user in users}
    result = []

    if users_res:
        for item in users_res.get("results", []):
            party_rk = item.get("party_rk")
            user = users_by_id.get(party_rk)
            if not user:
                continue
            result.append({
                "user": user,
                "score": float(item.get("score", 0.0)),
                "comment": "",
            })
    else:
        for user in users:
            result.append({
                "user": user,
                "score": 0.0,
                "comment": "",
            })

    logger.info("recommendation result by=%s count=%s", current_user.t_id, len(result))
    return result

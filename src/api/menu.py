from fastapi import APIRouter, status, Depends, HTTPException, Query
import logging
from src.api.schemas.user import UserSafe
from sqlalchemy.orm import aliased
from src.api.schemas.config import JWTResult
from src.core.auth_utils import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.db_settings import get_db
from src.models.models import UserModel, ActionModel, ChatModel
from sqlalchemy import select, exists, and_

router = APIRouter(tags=["Menu"])
logger = logging.getLogger(__name__)


@router.get(
    "/like_menu",
    status_code=status.HTTP_200_OK,
    response_model=list[UserSafe],
    summary="Люди, которые меня лайкнули",
    description="Люди, которые лайкнули меня и которых я могу лайкнуть в ответ",
)
async def like_menu(
    limit: int = Query(default=20, ge=1, le=20),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info("like_menu requested by user=%s limit=%s offset=%s", current_user.t_id, limit, offset)
    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404, detail="Current user not found")

    if not cur.is_active:
        raise HTTPException(status_code=403, detail="Current user is inactive")

    incoming_like = aliased(ActionModel)
    my_action = aliased(ActionModel)
    block_from_me = aliased(ActionModel)
    block_to_me = aliased(ActionModel)

    stmt = (
        select(UserModel)
        .join(incoming_like, incoming_like.actor_id == UserModel.t_id)
        .outerjoin(
            my_action,
            (my_action.actor_id == current_user.t_id) &
            (my_action.target_id == UserModel.t_id)
        )
        .outerjoin(
            block_from_me,
            (block_from_me.actor_id == current_user.t_id) &
            (block_from_me.target_id == UserModel.t_id) &
            (block_from_me.type == "BLOCK")
        )
        .outerjoin(
            block_to_me,
            (block_to_me.actor_id == UserModel.t_id) &
            (block_to_me.target_id == current_user.t_id) &
            (block_to_me.type == "BLOCK")
        )
        .where(
            incoming_like.target_id == current_user.t_id,
            incoming_like.type == "LIKE",
            UserModel.is_active == True,
            my_action.id.is_(None),
            block_from_me.id.is_(None),
        )
        .limit(limit)
        .offset(offset)
    )

    users = await db.scalars(stmt)
    users = users.all()
    logger.info("like_menu result user=%s count=%s", current_user.t_id, len(users))

    return [UserSafe.model_validate(user) for user in users]


@router.get(
    "/match_menu",
    status_code=status.HTTP_200_OK,
    response_model=list[UserSafe],
    summary="Мэтчи",
    description="Люди, с которыми произошел мэтч"
)
async def match_menu(
    limit: int = Query(default=20, ge=1, le=20),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info("match_menu requested by user=%s limit=%s offset=%s", current_user.t_id, limit, offset)
    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    incoming_like = aliased(ActionModel)
    outgoing_like = aliased(ActionModel)

    stmt = (
        select(UserModel)
        .join(incoming_like, incoming_like.actor_id == UserModel.t_id)
        .join(outgoing_like, outgoing_like.target_id == UserModel.t_id)
        .where(
            incoming_like.target_id == current_user.t_id,
            incoming_like.type == "LIKE",

            outgoing_like.actor_id == current_user.t_id,
            outgoing_like.type == "LIKE",

            UserModel.is_active == True,

            ~exists(
                select(1).where(
                    and_(
                        ChatModel.user1_id == current_user.t_id,
                        ChatModel.user2_id == UserModel.t_id
                    )
                )
            ),

            ~exists(
                select(1).where(
                    and_(
                        ChatModel.user1_id == UserModel.t_id,
                        ChatModel.user2_id == current_user.t_id
                    )
                )
            )
        )
        .limit(limit)
        .offset(offset)
    )

    users = await db.scalars(stmt)
    users = users.all()
    logger.info("match_menu result user=%s count=%s", current_user.t_id, len(users))

    return [UserSafe.model_validate(user) for user in users]



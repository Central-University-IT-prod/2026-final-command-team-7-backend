from sqlalchemy.ext.asyncio import AsyncSession
from src.models.models import UserModel, ChatModel, ActionModel
from fastapi import HTTPException
from sqlalchemy import select, and_, or_

async def get_active_user(t_id: str, db: AsyncSession) -> UserModel:
    user = await db.scalar(select(UserModel).where(UserModel.t_id == t_id))
    if not user:
        raise HTTPException(status_code=404)
    if not user.is_active:
        raise HTTPException(status_code=403)
    return user


async def get_chat_for_participant(chat_id: int, participant_id: str, db: AsyncSession) -> ChatModel:
    chat = await db.scalar(select(ChatModel).where(ChatModel.id == chat_id))
    if not chat:
        raise HTTPException(status_code=404)

    if participant_id not in (chat.user1_id, chat.user2_id):
        raise HTTPException(status_code=403)

    return chat


async def validate_chat_access(chat: ChatModel, current_user_id: str, db: AsyncSession) -> None:
    other_user_id = chat.user2_id if chat.user1_id == current_user_id else chat.user1_id
    await get_active_user(other_user_id, db)

    has_block = await db.scalar(
        select(ActionModel.id).where(
            ActionModel.type == "BLOCK",
            or_(
                and_(
                    ActionModel.actor_id == current_user_id,
                    ActionModel.target_id == other_user_id,
                ),
                and_(
                    ActionModel.actor_id == other_user_id,
                    ActionModel.target_id == current_user_id,
                ),
            ),
        )
    )

    if has_block:
        raise HTTPException(
            status_code=403,
            detail={"code": "FORBIDDEN", "message": "Chat is blocked"},
        )
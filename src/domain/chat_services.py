from src.api.schemas.chats import MessageCreate
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.models import MessageModel
from src.core.chat_utils import get_chat_for_participant, get_active_user, validate_chat_access

async def create_message(
    chat_id: int,
    sender_id: str,
    data: MessageCreate,
    db: AsyncSession,
) -> MessageModel:
    await get_active_user(sender_id, db)
    chat = await get_chat_for_participant(chat_id, sender_id, db)
    await validate_chat_access(chat, sender_id, db)

    message = MessageModel(
        chat_id=chat_id,
        sender_id=sender_id,
        type=data.type,
        content=data.content,
    )
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message
from fastapi import APIRouter, HTTPException, Depends, status, Query
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from src.api.schemas.chats import ChatReturn, MessageReturn, MessageCreate, ChatPreviewReturn
from src.api.docs import error_responses
from src.core.auth_utils import get_current_user
from src.api.schemas.config import JWTResult
from src.core.db_settings import get_db
from src.models.models import ActionModel, ChatModel, MessageModel, UserModel
from sqlalchemy import select, or_, and_
from src.core.chat_utils import get_active_user, get_chat_for_participant, validate_chat_access
from sqlalchemy import select, or_, case, func
from sqlalchemy.orm import aliased
from src.domain.chat_services import create_message
from src.core.websocket_manager import manager

router = APIRouter(tags=["Chats and messages"])
logger = logging.getLogger(__name__)

@router.post(
    "/chat",
    status_code=status.HTTP_201_CREATED,
    response_model=ChatReturn,
    summary="Создать чат",
    description="Создает чат между двумя пользователями при наличии взаимного лайка и отсутствии блокировки.",
    responses=error_responses(400, 401, 403, 404, 409, 422),
)
async def create_chat(user_id: str,
                      current_user: JWTResult = Depends(get_current_user),
                      db: AsyncSession = Depends(get_db)):
    logger.info("create_chat requested by=%s with=%s", current_user.t_id, user_id)
    await get_active_user(current_user.t_id, db)

    if current_user.t_id == user_id:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "You cannot create chat with yourself"}
        )

    await get_active_user(user_id, db)

    has_block = await db.scalar(
        select(ActionModel.id).where(
            ActionModel.type == "BLOCK",
            or_(
                and_(
                    ActionModel.actor_id == current_user.t_id,
                    ActionModel.target_id == user_id,
                ),
                and_(
                    ActionModel.actor_id == user_id,
                    ActionModel.target_id == current_user.t_id,
                ),
            ),
        )
    )
    if has_block:
        raise HTTPException(
            status_code=403,
            detail={"code": "FORBIDDEN", "message": "Chat is blocked"},
        )

    my_like = await db.scalar(
        select(ActionModel).where(
            ActionModel.actor_id == current_user.t_id,
            ActionModel.target_id == user_id,
            ActionModel.type == "LIKE",
        )
    )

    target_like = await db.scalar(
        select(ActionModel).where(
            ActionModel.actor_id == user_id,
            ActionModel.target_id == current_user.t_id,
            ActionModel.type == "LIKE",
        )
    )

    if not my_like or not target_like:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_REQUEST", "message": "Mutual like required"}
        )

    user1_id, user2_id = sorted([current_user.t_id, user_id])

    existing_chat = await db.scalar(
        select(ChatModel).where(
            ChatModel.user1_id == user1_id,
            ChatModel.user2_id == user2_id,
        )
    )

    if existing_chat:
        logger.info("create_chat already_exists by=%s with=%s", current_user.t_id, user_id)
        raise HTTPException(status_code=409)

    chat = ChatModel(
        user1_id=user1_id,
        user2_id=user2_id,
    )
    db.add(chat)

    await db.commit()
    await db.refresh(chat)
    logger.info("create_chat success chat_id=%s user1=%s user2=%s", chat.id, chat.user1_id, chat.user2_id)

    return ChatReturn.model_validate(chat)


@router.get(
    "/chat/{chat_id}/messages",
    status_code=status.HTTP_200_OK,
    response_model=list[MessageReturn],
    summary="Получить сообщения чата",
    description="Возвращает сообщения выбранного чата с пагинацией.",
    responses=error_responses(401, 403, 404, 422),
)
async def get_chat_messages(
    chat_id: int,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info(
        "get_chat_messages requested by=%s chat_id=%s limit=%s offset=%s",
        current_user.t_id,
        chat_id,
        limit,
        offset,
    )
    await get_active_user(current_user.t_id, db)
    chat = await get_chat_for_participant(chat_id, current_user.t_id, db)
    await validate_chat_access(chat, current_user.t_id, db)

    messages = await db.scalars(
        select(MessageModel)
        .where(MessageModel.chat_id == chat_id)
        .order_by(MessageModel.created_at.asc(), MessageModel.id.asc())
        .limit(limit)
        .offset(offset)
    )
    items = messages.all()
    logger.info("get_chat_messages result by=%s chat_id=%s count=%s", current_user.t_id, chat_id, len(items))
    return [MessageReturn.model_validate(message) for message in items]


@router.post(
    "/chat/{chat_id}/message",
    status_code=status.HTTP_201_CREATED,
    response_model=MessageReturn,
    summary="Отправить сообщение",
    description="Создает новое сообщение в чате и отправляет его всем участникам по WebSocket.",
    responses=error_responses(400, 401, 403, 404, 422),
)
async def add_chat_message(
    chat_id: int,
    data: MessageCreate,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info(
        "add_chat_message requested by=%s chat_id=%s type=%s content_len=%s",
        current_user.t_id,
        chat_id,
        data.type,
        len(data.content) if data.content else 0,
    )
    msg = await create_message(chat_id, current_user.t_id, data, db)

    await manager.broadcast(
        chat_id,
        {
            "type": "message",
            "chat_id": msg.chat_id,
            "message": {
                "id": msg.id,
                "sender_id": msg.sender_id,
                "type": msg.type,
                "content": msg.content,
                "created_at": msg.created_at.isoformat() if msg.created_at else None,
            },
        },
    )

    logger.info("add_chat_message success by=%s chat_id=%s message_id=%s", current_user.t_id, chat_id, msg.id)
    return MessageReturn.model_validate(msg)


@router.get(
    "/chat",
    status_code=status.HTTP_200_OK,
    response_model=list[ChatPreviewReturn],
    summary="Список моих чатов",
    description="Возвращает список чатов текущего пользователя с превью последнего сообщения.",
    responses=error_responses(401, 403, 404, 422),
)
async def get_my_chats(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    logger.info("get_my_chats requested by=%s limit=%s offset=%s", current_user.t_id, limit, offset)
    await get_active_user(current_user.t_id, db)

    other_user_id_expr = case(
        (ChatModel.user1_id == current_user.t_id, ChatModel.user2_id),
        else_=ChatModel.user1_id,
    ).label("other_user_id")

    last_message_subq = (
        select(
            MessageModel.chat_id,
            func.max(MessageModel.id).label("last_message_id"),
        )
        .group_by(MessageModel.chat_id)
        .subquery()
    )

    other_user = aliased(UserModel)
    last_message = aliased(MessageModel)

    stmt = (
        select(
            ChatModel.id.label("chat_id"),
            other_user_id_expr,
            other_user.name.label("other_user_name"),
            last_message.id.label("last_message_id"),
            last_message.type.label("last_message_type"),
            last_message.content.label("last_message_content"),
            last_message.created_at.label("last_message_created_at"),
        )
        .where(
            or_(
                ChatModel.user1_id == current_user.t_id,
                ChatModel.user2_id == current_user.t_id,
            )
        )
        .join(
            other_user,
            other_user.t_id == other_user_id_expr,
        )
        .outerjoin(
            last_message_subq,
            last_message_subq.c.chat_id == ChatModel.id,
        )
        .outerjoin(
            last_message,
            last_message.id == last_message_subq.c.last_message_id,
        )
        .order_by(
            last_message.created_at.desc().nullslast(),
            ChatModel.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )

    result = await db.execute(stmt)
    rows = result.all()
    logger.info("get_my_chats result by=%s count=%s", current_user.t_id, len(rows))

    return [
        ChatPreviewReturn(
            chat_id=row.chat_id,
            other_user_id=row.other_user_id,
            other_user_name=row.other_user_name,
            last_message_id=row.last_message_id,
            last_message_type=row.last_message_type,
            last_message_content=row.last_message_content,
            last_message_created_at=row.last_message_created_at,
        )
        for row in rows
    ]

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError
from src.api.schemas.chats import MessageCreate
from src.api.schemas.config import WSIncomingMessage
from src.core.access import decode_jwt_token
from src.core.chat_utils import get_active_user, get_chat_for_participant, validate_chat_access
from src.core.db_settings import asyncSessionLocal
from src.core.websocket_manager import manager
from src.domain.chat_services import create_message

router = APIRouter(tags=["WebSocket"])


def _extract_bearer_token(websocket: WebSocket) -> str | None:
    token = websocket.query_params.get("token")
    if not token:
        return None
    return token

@router.websocket("/ws/chat/{chat_id}")
@router.websocket("/api/ws/chat/{chat_id}")
async def chat_ws(websocket: WebSocket, chat_id: int):
    token = _extract_bearer_token(websocket)
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        jwt_user = decode_jwt_token(token)
    except HTTPException:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_id = jwt_user.t_id

    try:
        async with asyncSessionLocal() as db:
            await get_active_user(user_id, db)
            chat = await get_chat_for_participant(chat_id, user_id, db)
            await validate_chat_access(chat, user_id, db)
    except HTTPException:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(chat_id, user_id, websocket)

    try:
        while True:
            try:
                raw_payload = await websocket.receive_json()
            except ValueError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "code": "BAD_REQUEST",
                        "message": "Invalid JSON payload",
                    }
                )
                continue

            try:
                payload = WSIncomingMessage.model_validate(raw_payload)
            except ValidationError:
                await websocket.send_json(
                    {
                        "type": "error",
                        "code": "BAD_REQUEST",
                        "message": "Invalid websocket payload",
                    }
                )
                continue

            try:
                async with asyncSessionLocal() as db:
                    message = await create_message(
                        chat_id=chat_id,
                        sender_id=user_id,
                        data=MessageCreate(type="TEXT", content=payload.content),
                        db=db,
                    )
            except HTTPException as exc:
                if exc.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND):
                    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                    break

                await websocket.send_json(
                    {
                        "type": "error",
                        "code": "BAD_REQUEST",
                        "message": "Failed to create message",
                    }
                )
                continue

            await manager.broadcast(
                chat_id,
                {
                    "type": "message",
                    "chat_id": message.chat_id,
                    "message": {
                        "id": message.id,
                        "sender_id": message.sender_id,
                        "type": message.type,
                        "content": message.content,
                        "created_at": message.created_at.isoformat(),
                    },
                },
            )

    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(chat_id, user_id, websocket)

from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional

class ChatReturn(BaseModel):
    model_config = {
        "from_attributes": True
    }

    id: int
    user1_id: str
    user2_id: str


class MessageCreate(BaseModel):
    type: str = Field(min_length=1, max_length=50)
    content: str = Field(min_length=1, max_length=4000)


class MessageReturn(BaseModel):
    model_config = {
        "from_attributes": True
    }

    id: int
    chat_id: int
    sender_id: str
    type: str
    content: str
    created_at: datetime


class ChatPreviewReturn(BaseModel):
    chat_id: int
    other_user_id: str
    other_user_name: str
    last_message_id: Optional[int] = None
    last_message_type: Optional[str] = None
    last_message_content: Optional[str] = None
    last_message_created_at: Optional[datetime] = None
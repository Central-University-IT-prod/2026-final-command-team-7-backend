from pydantic import BaseModel, Field
from typing import Literal

class JWTResult(BaseModel):
    t_id: str
    role: str


class WSIncomingMessage(BaseModel):
    type: Literal["message"]
    content: str = Field(min_length=1, max_length=4000)
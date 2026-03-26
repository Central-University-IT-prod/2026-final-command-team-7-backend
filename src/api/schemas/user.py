from datetime import datetime

from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional


class Role(Enum):
    ADMIN = "ADMIN"
    USER = "USER"



class UserRegister(BaseModel):
    t_id: str
    name: str
    role: Optional[Role] = Field(default=Role.USER)
    isActive: Optional[bool] = Field(default=True)
    about: str = None
    age: int = Field(ge=18, le=100)
    city: str = None
    gender: str
    mcc: list[str] = None


class UserReturn(BaseModel):
    model_config = {
        "from_attributes": True
    }

    t_id: str
    name: str
    is_active: bool
    block_reason: Optional[str]
    avatar_source: Optional[str]
    avatar_id: Optional[int]
    role: Optional[Role]
    about: Optional[str]
    age: int
    city: Optional[str]
    gender: str
    mcc: Optional[list]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]


class RegisterOut(BaseModel):
    jwt_token: str
    user: UserReturn


class UserSafe(BaseModel):
    model_config = {
        "from_attributes": True
    }
    t_id: str
    avatar_source: Optional[str]
    avatar_id: Optional[int]
    name: str
    age: int
    city: str
    about: str


class UserUpdate(BaseModel):
    about: Optional[str] = None
    gender: Optional[str] = None
    mcc: Optional[list[str]] = None



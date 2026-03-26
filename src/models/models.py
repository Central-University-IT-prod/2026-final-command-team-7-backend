from sqlalchemy import Boolean, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import Integer, String, Text, DateTime
from typing import Optional
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime
from sqlalchemy import func
from sqlalchemy import UniqueConstraint, CheckConstraint

class Base(DeclarativeBase):
    pass


class UserModel(Base):
    __tablename__ = "users"

    t_id: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default='true')
    block_reason: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    avatar_source: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    avatar_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String, nullable=False, server_default="USER")
    about: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    gender: Mapped[str] = mapped_column(String)
    mcc: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

class ActionModel(Base):
    __tablename__ = "actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    target_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint("actor_id", "target_id", name="uq_action_actor_target"),
        CheckConstraint("actor_id <> target_id", name="ck_action_no_self"),
    )


class ReportModel(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    target_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    source_type: Mapped[str] = mapped_column(String, nullable=False)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, server_default="REVIEW")

    __table_args__ = (
        UniqueConstraint(
            "actor_id",
            "target_id",
            "source_type",
            "source_id",
            name="uq_report_duplicate"
        ),
    )


class UserPhotoModel(Base):
    __tablename__ = "user_photos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    t_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    storage_key: Mapped[str] = mapped_column(String, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False)


class ChatModel(Base):
    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user1_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    user2_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)

    __table_args__ = (
        UniqueConstraint("user1_id", "user2_id", name="uq_chat_users_pair"),
        CheckConstraint("user1_id <> user2_id", name="ck_chat_no_self"),
    )


class MessageModel(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[int] = mapped_column(ForeignKey("chats.id"), nullable=False)
    sender_id: Mapped[str] = mapped_column(ForeignKey("users.t_id"), nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False, server_default="TEXT")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    

class TUserModel(Base):
    __tablename__ = "t_users"
    
    party_rk: Mapped[str] = mapped_column(String, unique=True, primary_key=True, index=True)
    mcc_codes: Mapped[str] = mapped_column(String)
    merchant_nm: Mapped[str] = mapped_column(String)
    

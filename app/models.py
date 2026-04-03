from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List


# ==================== User ====================
class UserBase(SQLModel):
    username: str = Field(index=True, unique=True, min_length=3, max_length=50)
    email: str = Field(index=True, unique=True, max_length=255)
    is_active: bool = Field(default=True)
    yggdrasil_ip: Optional[str] = Field(default=None, index=True, max_length=64)
    public_key: Optional[str] = Field(default=None)


class User(UserBase, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str = Field(max_length=255)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_seen: Optional[datetime] = Field(default=None)

    # Связи
    messages_sent: List["Message"] = Relationship(
        back_populates="sender",
        sa_relationship_kwargs={"foreign_keys": "Message.sender_id"}
    )
    messages_received: List["Message"] = Relationship(
        back_populates="receiver",
        sa_relationship_kwargs={"foreign_keys": "Message.receiver_id"}
    )


# ==================== Message ====================
class MessageBase(SQLModel):
    content: str = Field(min_length=1, max_length=10000)
    is_read: bool = Field(default=False)
    is_yggdrasil: bool = Field(default=False)
    encrypted: bool = Field(default=False)


class Message(MessageBase, table=True):
    __tablename__ = "messages"

    id: Optional[int] = Field(default=None, primary_key=True)
    sender_id: int = Field(foreign_key="users.id", ondelete="CASCADE", index=True)
    receiver_id: int = Field(foreign_key="users.id", ondelete="CASCADE", index=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)

    # Связи
    sender: Optional[User] = Relationship(
        back_populates="messages_sent",
        sa_relationship_kwargs={"foreign_keys": "[Message.sender_id]"}
    )
    receiver: Optional[User] = Relationship(
        back_populates="messages_received",
        sa_relationship_kwargs={"foreign_keys": "[Message.receiver_id]"}
    )


# ==================== Схемы для API (без таблицы) ====================
class UserCreate(SQLModel):
    username: str
    email: str
    password: str


class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class Token(SQLModel):
    access_token: str
    token_type: str


class MessageCreate(SQLModel):
    content: str
    receiver_id: int


class MessageResponse(MessageBase):
    id: int
    sender_id: int
    receiver_id: int
    timestamp: datetime

    class Config:
        from_attributes = True


class MessageHistoryResponse(MessageResponse):
    sender: Optional[UserResponse] = None
    receiver: Optional[UserResponse] = None
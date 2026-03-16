"""Pydantic 模型 —— 请求/响应数据的校验和序列化"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# ---- 枚举 ----
class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# ---- 用户相关 ----
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)


class UserResponse(BaseModel):
    id: int
    username: str
    is_active: bool

    model_config = {"from_attributes": True}


# ---- Token ----
class Token(BaseModel):
    access_token: str
    token_type: str


# ---- Todo 相关 ----
class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="")
    priority: Priority = Field(default=Priority.medium)


class TodoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    priority: Priority | None = None
    completed: bool | None = None


class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    priority: str
    completed: bool
    created_at: datetime
    updated_at: datetime | None = None
    owner_id: int

    model_config = {"from_attributes": True}

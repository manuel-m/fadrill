from enum import StrEnum
from typing import Annotated
from uuid import uuid4

from pydantic import BaseModel, EmailStr, Field

from .common import CreatedAt

Username = Annotated[str, Field(min_length=1, max_length=50)]
FullName = Annotated[str, Field(min_length=1, max_length=100)]


class Role(StrEnum):
    ADMIN = "admin"
    OPERATOR = "operator"
    SUPERVISOR = "supervisor"


class UserProfile(BaseModel):
    full_name: FullName
    avatar_url: str | None = None


class User(BaseModel):
    public_id: str = Field(default_factory=lambda: str(uuid4()))
    username: Username
    email: EmailStr
    role: Role
    profile: UserProfile
    created_at: CreatedAt


USER_PROJECTION = {k: 1 for k in User.model_fields} | {"_id": 0}


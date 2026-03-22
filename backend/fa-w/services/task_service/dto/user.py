from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from service_common.models.user import FullName, Role, Username


class UserProfileCreate(BaseModel):
    full_name: FullName
    avatar_url: str | None = None


class UserCreate(BaseModel):
    username: Username
    email: EmailStr
    role: Role
    profile: UserProfileCreate


class UserProfileUpdate(BaseModel):
    full_name: FullName | None = None
    avatar_url: str | None = None


class UserUpdate(BaseModel):
    username: Username | None = None
    email: EmailStr | None = None
    role: Role | None = None
    profile: UserProfileUpdate | None = None


class UserProfileResponse(BaseModel):
    full_name: str
    avatar_url: str | None


class UserResponse(BaseModel):
    id: str = Field(validation_alias="public_id")
    username: str
    email: str
    role: Role
    profile: UserProfileResponse
    created_at: datetime

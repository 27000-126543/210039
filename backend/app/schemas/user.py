from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from datetime import datetime

from app.schemas.common import TimestampMixin


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None
    role: str = "researcher"


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    group_id: Optional[UUID] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(UserBase, TimestampMixin):
    id: UUID
    is_active: bool
    group_id: Optional[UUID] = None

    class Config:
        from_attributes = True


class UserWithGroup(UserResponse):
    group_name: Optional[str] = None


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TokenData(BaseModel):
    user_id: Optional[UUID] = None
    username: Optional[str] = None


class ResearchGroupBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class ResearchGroupCreate(ResearchGroupBase):
    leader_id: Optional[UUID] = None


class ResearchGroupUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    leader_id: Optional[UUID] = None
    status: Optional[str] = None


class ResearchGroupResponse(ResearchGroupBase, TimestampMixin):
    id: UUID
    leader_id: Optional[UUID] = None
    status: str
    consecutive_errors: int

    class Config:
        from_attributes = True


class ResearchGroupWithMembers(ResearchGroupResponse):
    members: List[UserResponse] = []

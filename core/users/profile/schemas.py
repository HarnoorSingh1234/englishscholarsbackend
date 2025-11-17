"""Pydantic schemas for user profile operations."""

from datetime import datetime
from typing import Any, Dict, Generic, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")


class UserProfileBase(BaseModel):
    first_name: Optional[str] = Field(None, max_length=120)
    last_name: Optional[str] = Field(None, max_length=120)
    display_name: Optional[str] = Field(None, max_length=255)
    phone_number: Optional[str] = Field(None, max_length=32)
    address_line1: Optional[str] = Field(None, max_length=255)
    address_line2: Optional[str] = Field(None, max_length=255)
    city: Optional[str] = Field(None, max_length=120)
    state: Optional[str] = Field(None, max_length=120)
    postal_code: Optional[str] = Field(None, max_length=32)
    country: Optional[str] = Field(None, max_length=120)
    notes: Optional[str] = None


class UserProfileUpdate(UserProfileBase):
    """Payload for updating an existing user profile."""

    is_active: Optional[bool] = None


class AvatarUploadDetails(BaseModel):
    key: str
    upload: Dict[str, Any]
    cdn_url: Optional[str] = None


class AvatarUploadResponse(AvatarUploadDetails):
    pass


class UserProfileResponse(UserProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workos_id: str
    email: EmailStr
    role: str
    avatar_url: Optional[str] = None
    avatar_key: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]
    avatar_upload: Optional[AvatarUploadDetails] = None


class PublicUserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    workos_id: str
    display_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Optional[str] = None


class AvatarUploadRequest(BaseModel):
    filename: str = Field(..., max_length=255)
    content_type: str = Field(..., max_length=255)


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: Optional[T] = None

"""Schemas for contact form operations."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class ContactFormSubmit(BaseModel):
    """Schema for public contact form submission."""
    full_name: str = Field(..., min_length=2, max_length=255)
    phone_number: str = Field(..., min_length=7, max_length=50)
    email: EmailStr
    preferred_course: str = Field(..., max_length=255)


class ContactFormUpdate(BaseModel):
    """Schema for updating submission status."""
    is_contacted: Optional[bool] = None
    notes: Optional[str] = None


class ContactFormResponse(BaseModel):
    """Schema for contact form response."""
    id: UUID
    full_name: str
    phone_number: str
    email: str
    preferred_course: str
    is_contacted: bool
    contacted_by: Optional[UUID]
    contacted_at: Optional[datetime]
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class ContactFormListResponse(BaseModel):
    """Schema for paginated contact form list."""
    submissions: List[ContactFormResponse]
    total: int
    page: int
    limit: int


class ContactFormStatistics(BaseModel):
    """Schema for contact form statistics."""
    total_submissions: int
    by_course: dict
    contacted_count: int
    pending_count: int

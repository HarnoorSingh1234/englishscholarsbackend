"""Schemas for passage operations."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from models import DifficultyLevel, SectionType
from pydantic import BaseModel, Field


class PassageBase(BaseModel):
    """Base schema for passage."""
    title: str = Field(..., max_length=500)
    section_type: SectionType
    difficulty: Optional[DifficultyLevel] = None
    content: str
    instructions: Optional[str] = None
    word_count: Optional[int] = None
    time_limit_minutes: Optional[int] = None
    tags: List[str] = Field(default_factory=list)
    topic_category: Optional[str] = Field(None, max_length=255)
    is_active: bool = True


class PassageCreate(PassageBase):
    """Schema for creating a new passage."""
    pass


class PassageUpdate(BaseModel):
    """Schema for updating a passage."""
    title: Optional[str] = Field(None, max_length=500)
    section_type: Optional[SectionType] = None
    difficulty: Optional[DifficultyLevel] = None
    content: Optional[str] = None
    instructions: Optional[str] = None
    word_count: Optional[int] = None
    time_limit_minutes: Optional[int] = None
    tags: Optional[List[str]] = None
    topic_category: Optional[str] = None
    is_active: Optional[bool] = None


class PassageResponse(PassageBase):
    """Schema for passage response."""
    id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PassageListResponse(BaseModel):
    """Schema for paginated passage list."""
    passages: List[PassageResponse]
    total: int
    page: int
    limit: int

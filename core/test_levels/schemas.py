"""Schemas for test level operations."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TestLevelBase(BaseModel):
    """Base schema for test level."""
    name: str = Field(..., max_length=100, description="Level name (e.g., Easy, Medium, Hard, PYQ)")
    slug: str = Field(..., max_length=100, description="URL-friendly slug (e.g., easy, medium, hard)")
    description: Optional[str] = Field(None, description="Detailed description of the level")
    display_order: int = Field(0, description="Display order for sorting in UI")
    color_code: Optional[str] = Field(None, max_length=7, description="Hex color code (e.g., #4CAF50)")
    is_active: bool = Field(True, description="Whether the level is active")


class TestLevelCreate(TestLevelBase):
    """Schema for creating a new test level."""
    pass


class TestLevelUpdate(BaseModel):
    """Schema for updating a test level."""
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    display_order: Optional[int] = None
    color_code: Optional[str] = Field(None, max_length=7)
    is_active: Optional[bool] = None


class TestLevelResponse(TestLevelBase):
    """Schema for test level response."""
    id: UUID
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

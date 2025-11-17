"""Schemas for question operations."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from models import QuestionType
from pydantic import BaseModel, Field


class QuestionBase(BaseModel):
    """Base schema for question."""
    question_number: int = Field(..., ge=1)
    question_type: QuestionType
    question_text: str
    options: Optional[List[str]] = None
    correct_answer: Optional[Any] = None  # Can be string, list, dict
    points: float = Field(1.0, ge=0)
    grading_rubric: Optional[Dict[str, Any]] = None


class QuestionCreate(QuestionBase):
    """Schema for creating a new question."""
    pass


class QuestionBulkCreate(BaseModel):
    """Schema for bulk creating questions."""
    questions: List[QuestionCreate]


class QuestionUpdate(BaseModel):
    """Schema for updating a question."""
    question_number: Optional[int] = Field(None, ge=1)
    question_type: Optional[QuestionType] = None
    question_text: Optional[str] = None
    options: Optional[List[str]] = None
    correct_answer: Optional[Any] = None
    points: Optional[float] = Field(None, ge=0)
    grading_rubric: Optional[Dict[str, Any]] = None


class QuestionResponse(QuestionBase):
    """Schema for question response."""
    id: UUID
    passage_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True

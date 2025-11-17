"""API routes for question management."""

import logging
from typing import List, Optional
from uuid import UUID

from core.passages import service as passage_service
from core.questions import schemas, service
from database import get_db
from dependencies.auth import get_current_user_required
from fastapi import APIRouter, Depends, Query, status
from models import QuestionType
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/passages", tags=["Questions"])


@router.post("/{passage_id}/questions", response_model=List[schemas.QuestionResponse], status_code=status.HTTP_201_CREATED)
async def create_questions_bulk(
    passage_id: UUID,
    data: schemas.QuestionBulkCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Add questions to a passage (bulk create).
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can create questions",
        )
    
    # Verify passage exists
    await passage_service.ensure_passage(db, passage_id)
    
    # Convert Pydantic models to dicts
    questions_data = [q.model_dump() for q in data.questions]
    
    questions = await service.create_questions_bulk(db, passage_id, questions_data)
    return questions


@router.get("/{passage_id}/questions", response_model=List[schemas.QuestionResponse])
async def list_passage_questions(
    passage_id: UUID,
    question_type: Optional[QuestionType] = Query(None, description="Filter by question type"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get all questions for a passage.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can view questions",
        )
    
    # Verify passage exists
    await passage_service.ensure_passage(db, passage_id)
    
    questions = await service.list_questions_by_passage(db, passage_id, question_type)
    return questions


# Also add a separate questions router for individual operations
questions_router = APIRouter(prefix="/questions", tags=["Questions"])


@questions_router.get("/{question_id}", response_model=schemas.QuestionResponse)
async def get_question(
    question_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get a specific question by ID.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can view questions",
        )
    
    question = await service.ensure_question(db, question_id)
    return question


@questions_router.put("/{question_id}", response_model=schemas.QuestionResponse)
async def update_question(
    question_id: UUID,
    data: schemas.QuestionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Update a question.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update questions",
        )
    
    question = await service.ensure_question(db, question_id)
    updates = data.model_dump(exclude_unset=True)
    question = await service.update_question(db, question, updates)
    return question


@questions_router.delete("/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(
    question_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Delete a question permanently.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete questions",
        )
    
    question = await service.ensure_question(db, question_id)
    await service.delete_question(db, question)
    return None

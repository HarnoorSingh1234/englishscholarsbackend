"""Service layer for question CRUD operations."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from models import Question, QuestionType
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def list_questions_by_passage(
    db: AsyncSession,
    passage_id: UUID,
    question_type: Optional[QuestionType] = None,
) -> List[Question]:
    """Return all questions for a passage."""
    stmt = select(Question).where(Question.passage_id == passage_id).order_by(Question.question_number)
    
    if question_type:
        stmt = stmt.where(Question.question_type == question_type)
    
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_question_by_id(db: AsyncSession, question_id: UUID) -> Optional[Question]:
    """Return a question by ID if it exists."""
    stmt = select(Question).where(Question.id == question_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def ensure_question(db: AsyncSession, question_id: UUID) -> Question:
    """Return a question by ID or raise 404."""
    question = await get_question_by_id(db, question_id)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        )
    return question


async def create_question(
    db: AsyncSession,
    *,
    passage_id: UUID,
    question_number: int,
    question_type: QuestionType,
    question_text: str,
    options: Optional[List[str]],
    correct_answer: Optional[any],
    points: float,
    grading_rubric: Optional[dict],
) -> Question:
    """Create a new question."""
    question = Question(
        passage_id=passage_id,
        question_number=question_number,
        question_type=question_type,
        question_text=question_text,
        options=options,
        correct_answer=correct_answer,
        points=points,
        grading_rubric=grading_rubric,
    )
    db.add(question)
    await db.commit()
    await db.refresh(question)
    
    logger.info("Created question %s for passage %s", question.id, passage_id)
    return question


async def create_questions_bulk(
    db: AsyncSession,
    passage_id: UUID,
    questions_data: List[dict],
) -> List[Question]:
    """Create multiple questions at once."""
    questions = []
    for data in questions_data:
        question = Question(
            passage_id=passage_id,
            question_number=data["question_number"],
            question_type=data["question_type"],
            question_text=data["question_text"],
            options=data.get("options"),
            correct_answer=data.get("correct_answer"),
            points=data.get("points", 1.0),
            grading_rubric=data.get("grading_rubric"),
        )
        questions.append(question)
        db.add(question)
    
    await db.commit()
    for question in questions:
        await db.refresh(question)
    
    logger.info("Created %d questions for passage %s", len(questions), passage_id)
    return questions


async def update_question(
    db: AsyncSession,
    question: Question,
    updates: dict,
) -> Question:
    """Update a question with the provided fields."""
    for key, value in updates.items():
        if value is not None or key in ["options", "correct_answer", "grading_rubric"]:
            setattr(question, key, value)
    
    await db.commit()
    await db.refresh(question)
    
    logger.info("Updated question %s", question.id)
    return question


async def delete_question(db: AsyncSession, question: Question) -> None:
    """Permanently delete a question."""
    await db.delete(question)
    await db.commit()
    
    logger.info("Deleted question %s", question.id)

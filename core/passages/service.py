"""Service layer for passage CRUD operations."""

import logging
from typing import List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from models import DifficultyLevel, Passage, SectionType
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def list_passages(
    db: AsyncSession,
    *,
    section_type: Optional[SectionType] = None,
    difficulty: Optional[DifficultyLevel] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    tags: Optional[List[str]] = None,
    page: int = 1,
    limit: int = 20,
) -> Tuple[List[Passage], int]:
    """Return paginated passages with filters."""
    stmt = select(Passage).order_by(Passage.created_at.desc())
    
    # Apply filters
    if section_type:
        stmt = stmt.where(Passage.section_type == section_type)
    if difficulty:
        stmt = stmt.where(Passage.difficulty == difficulty)
    if is_active is not None:
        stmt = stmt.where(Passage.is_active == is_active)
    if search:
        search_pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                Passage.title.ilike(search_pattern),
                Passage.content.ilike(search_pattern),
                Passage.topic_category.ilike(search_pattern),
            )
        )
    if tags:
        # Filter passages that contain any of the specified tags
        for tag in tags:
            stmt = stmt.where(Passage.tags.contains([tag]))
    
    # Get total count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()
    
    # Apply pagination
    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)
    
    result = await db.execute(stmt)
    passages = list(result.scalars().all())
    
    return passages, total


async def get_passage_by_id(db: AsyncSession, passage_id: UUID) -> Optional[Passage]:
    """Return a passage by ID if it exists."""
    stmt = select(Passage).where(Passage.id == passage_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def ensure_passage(db: AsyncSession, passage_id: UUID) -> Passage:
    """Return a passage by ID or raise 404."""
    passage = await get_passage_by_id(db, passage_id)
    if not passage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Passage not found",
        )
    return passage


async def create_passage(
    db: AsyncSession,
    *,
    title: str,
    section_type: SectionType,
    difficulty: Optional[DifficultyLevel],
    content: str,
    instructions: Optional[str],
    word_count: Optional[int],
    time_limit_minutes: Optional[int],
    tags: List[str],
    topic_category: Optional[str],
    created_by: UUID,
) -> Passage:
    """Create a new passage."""
    passage = Passage(
        title=title,
        section_type=section_type,
        difficulty=difficulty,
        content=content,
        instructions=instructions,
        word_count=word_count,
        time_limit_minutes=time_limit_minutes,
        tags=tags,
        topic_category=topic_category,
        created_by=created_by,
        is_active=True,
    )
    db.add(passage)
    await db.commit()
    await db.refresh(passage)
    
    logger.info("Created passage %s (%s) by user %s", passage.id, passage.title, created_by)
    return passage


async def update_passage(
    db: AsyncSession,
    passage: Passage,
    updates: dict,
) -> Passage:
    """Update a passage with the provided fields."""
    for key, value in updates.items():
        if value is not None or key in ["instructions", "word_count", "time_limit_minutes", "topic_category"]:
            setattr(passage, key, value)
    
    await db.commit()
    await db.refresh(passage)
    
    logger.info("Updated passage %s", passage.id)
    return passage


async def delete_passage(db: AsyncSession, passage: Passage) -> None:
    """Soft delete a passage by setting is_active to False."""
    passage.is_active = False
    await db.commit()
    
    logger.info("Soft deleted passage %s", passage.id)

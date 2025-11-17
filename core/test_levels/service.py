"""Service layer for test level CRUD operations."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from models import TestLevel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def list_test_levels(
    db: AsyncSession,
    *,
    is_active: Optional[bool] = None,
) -> List[TestLevel]:
    """Return all test levels, optionally filtered by active status."""
    stmt = select(TestLevel).order_by(TestLevel.display_order, TestLevel.name)
    
    if is_active is not None:
        stmt = stmt.where(TestLevel.is_active == is_active)
    
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_test_level_by_id(db: AsyncSession, level_id: UUID) -> Optional[TestLevel]:
    """Return a test level by ID if it exists."""
    stmt = select(TestLevel).where(TestLevel.id == level_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def ensure_test_level(db: AsyncSession, level_id: UUID) -> TestLevel:
    """Return a test level by ID or raise 404."""
    level = await get_test_level_by_id(db, level_id)
    if not level:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test level not found",
        )
    return level


async def get_test_level_by_slug(db: AsyncSession, slug: str) -> Optional[TestLevel]:
    """Return a test level by slug if it exists."""
    stmt = select(TestLevel).where(TestLevel.slug == slug)
    result = await db.execute(stmt)
    return result.scalars().first()


async def create_test_level(
    db: AsyncSession,
    *,
    name: str,
    slug: str,
    description: Optional[str],
    display_order: int,
    color_code: Optional[str],
    created_by: UUID,
) -> TestLevel:
    """Create a new test level."""
    # Check for duplicate slug
    existing = await get_test_level_by_slug(db, slug)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Test level with slug '{slug}' already exists",
        )
    
    level = TestLevel(
        name=name,
        slug=slug,
        description=description,
        display_order=display_order,
        color_code=color_code,
        created_by=created_by,
        is_active=True,
    )
    db.add(level)
    await db.commit()
    await db.refresh(level)
    
    logger.info("Created test level %s (slug=%s) by user %s", level.id, slug, created_by)
    return level


async def update_test_level(
    db: AsyncSession,
    level: TestLevel,
    updates: dict,
) -> TestLevel:
    """Update a test level with the provided fields."""
    for key, value in updates.items():
        if value is not None:
            setattr(level, key, value)
    
    await db.commit()
    await db.refresh(level)
    
    logger.info("Updated test level %s", level.id)
    return level


async def delete_test_level(db: AsyncSession, level: TestLevel) -> None:
    """Soft delete a test level by setting is_active to False."""
    level.is_active = False
    await db.commit()
    
    logger.info("Soft deleted test level %s", level.id)

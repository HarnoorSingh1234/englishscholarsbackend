"""API routes for test level management."""

import logging
from typing import List, Optional
from uuid import UUID

from core.test_levels import schemas, service
from database import get_db
from dependencies.auth import get_current_user_required
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/test-levels", tags=["Test Levels"])


@router.get("", response_model=List[schemas.TestLevelResponse])
async def list_test_levels(
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    List all test levels.
    
    **Access:** student, teacher, admin
    """
    levels = await service.list_test_levels(db, is_active=is_active)
    return levels


@router.get("/{level_id}", response_model=schemas.TestLevelResponse)
async def get_test_level(
    level_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get a specific test level by ID.
    
    **Access:** student, teacher, admin
    """
    level = await service.ensure_test_level(db, level_id)
    return level


@router.post("", response_model=schemas.TestLevelResponse, status_code=status.HTTP_201_CREATED)
async def create_test_level(
    data: schemas.TestLevelCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Create a new test level.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can create test levels",
        )
    
    level = await service.create_test_level(
        db,
        name=data.name,
        slug=data.slug,
        description=data.description,
        display_order=data.display_order,
        color_code=data.color_code,
        created_by=UUID(current_user["sub"]),
    )
    return level


@router.put("/{level_id}", response_model=schemas.TestLevelResponse)
async def update_test_level(
    level_id: UUID,
    data: schemas.TestLevelUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Update a test level.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update test levels",
        )
    
    level = await service.ensure_test_level(db, level_id)
    updates = data.model_dump(exclude_unset=True)
    level = await service.update_test_level(db, level, updates)
    return level


@router.delete("/{level_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test_level(
    level_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Soft delete a test level (set is_active=False).
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete test levels",
        )
    
    level = await service.ensure_test_level(db, level_id)
    await service.delete_test_level(db, level)
    return None

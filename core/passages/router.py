"""API routes for passage management."""

import logging
from typing import List, Optional
from uuid import UUID

from core.passages import schemas, service
from database import get_db
from dependencies.auth import get_current_user_required
from fastapi import APIRouter, Depends, Query, status
from models import DifficultyLevel, SectionType
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/passages", tags=["Passages"])


@router.get("", response_model=schemas.PassageListResponse)
async def list_passages(
    section_type: Optional[SectionType] = Query(None, description="Filter by section type"),
    difficulty: Optional[DifficultyLevel] = Query(None, description="Filter by difficulty"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search in title, content, or topic"),
    tags: Optional[List[str]] = Query(None, description="Filter by tags"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    List all passages with optional filters.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can list passages",
        )
    
    passages, total = await service.list_passages(
        db,
        section_type=section_type,
        difficulty=difficulty,
        is_active=is_active,
        search=search,
        tags=tags,
        page=page,
        limit=limit,
    )
    
    return {
        "passages": passages,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/{passage_id}", response_model=schemas.PassageResponse)
async def get_passage(
    passage_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get a specific passage by ID.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can view passages",
        )
    
    passage = await service.ensure_passage(db, passage_id)
    return passage


@router.post("", response_model=schemas.PassageResponse, status_code=status.HTTP_201_CREATED)
async def create_passage(
    data: schemas.PassageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Create a new passage.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can create passages",
        )
    
    passage = await service.create_passage(
        db,
        title=data.title,
        section_type=data.section_type,
        difficulty=data.difficulty,
        content=data.content,
        instructions=data.instructions,
        word_count=data.word_count,
        time_limit_minutes=data.time_limit_minutes,
        tags=data.tags,
        topic_category=data.topic_category,
        created_by=UUID(current_user["sub"]),
    )
    return passage


@router.put("/{passage_id}", response_model=schemas.PassageResponse)
async def update_passage(
    passage_id: UUID,
    data: schemas.PassageUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Update a passage.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update passages",
        )
    
    passage = await service.ensure_passage(db, passage_id)
    updates = data.model_dump(exclude_unset=True)
    passage = await service.update_passage(db, passage, updates)
    return passage


@router.delete("/{passage_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_passage(
    passage_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Soft delete a passage (set is_active=False).
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete passages",
        )
    
    passage = await service.ensure_passage(db, passage_id)
    await service.delete_passage(db, passage)
    return None

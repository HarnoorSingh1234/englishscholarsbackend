"""API routes for contact form management."""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from core.contact_form import schemas, service
from database import get_db
from dependencies.auth import get_current_user_optional, get_current_user_required
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/contact-form", tags=["Contact Form"])


@router.post("/submit", response_model=schemas.ContactFormResponse, status_code=status.HTTP_201_CREATED)
async def submit_contact_form(
    data: schemas.ContactFormSubmit,
    db: AsyncSession = Depends(get_db),
):
    """
    Submit a contact form (public endpoint).
    
    **Access:** Public (no authentication required)
    """
    submission = await service.create_submission(
        db,
        full_name=data.full_name,
        phone_number=data.phone_number,
        email=data.email,
        preferred_course=data.preferred_course,
    )
    return submission


@router.get("/submissions", response_model=schemas.ContactFormListResponse)
async def list_submissions(
    is_contacted: Optional[bool] = Query(None, description="Filter by contacted status"),
    preferred_course: Optional[str] = Query(None, description="Filter by course"),
    search: Optional[str] = Query(None, description="Search in name, email, or phone"),
    start_date: Optional[datetime] = Query(None, description="Filter from date"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    List all contact form submissions with filters.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can view submissions",
        )
    
    submissions, total = await service.list_submissions(
        db,
        is_contacted=is_contacted,
        preferred_course=preferred_course,
        search=search,
        start_date=start_date,
        page=page,
        limit=limit,
    )
    
    return {
        "submissions": submissions,
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/submissions/{submission_id}", response_model=schemas.ContactFormResponse)
async def get_submission(
    submission_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get a specific submission by ID.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can view submissions",
        )
    
    submission = await service.ensure_submission(db, submission_id)
    return submission


@router.put("/submissions/{submission_id}", response_model=schemas.ContactFormResponse)
async def update_submission(
    submission_id: UUID,
    data: schemas.ContactFormUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Update submission status (mark as contacted, add notes).
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can update submissions",
        )
    
    submission = await service.ensure_submission(db, submission_id)
    updates = data.model_dump(exclude_unset=True)
    user_id = UUID(current_user["sub"])
    submission = await service.update_submission(db, submission, updates, user_id)
    return submission


@router.delete("/submissions/{submission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_submission(
    submission_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Delete a submission (for spam).
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can delete submissions",
        )
    
    submission = await service.ensure_submission(db, submission_id)
    await service.delete_submission(db, submission)
    return None


@router.get("/statistics", response_model=schemas.ContactFormStatistics)
async def get_statistics(
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get contact form statistics.
    
    **Access:** admin, teacher
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and teachers can view statistics",
        )
    
    stats = await service.get_statistics(db, start_date, end_date)
    return stats

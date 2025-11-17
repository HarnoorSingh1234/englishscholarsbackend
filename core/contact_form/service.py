"""Service layer for contact form operations."""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from models import ContactFormSubmission
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


async def create_submission(
    db: AsyncSession,
    *,
    full_name: str,
    phone_number: str,
    email: str,
    preferred_course: str,
) -> ContactFormSubmission:
    """Create a new contact form submission."""
    submission = ContactFormSubmission(
        full_name=full_name,
        phone_number=phone_number,
        email=email,
        preferred_course=preferred_course,
        is_contacted=False,
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)
    
    logger.info("New contact form submission from %s (%s)", full_name, email)
    return submission


async def list_submissions(
    db: AsyncSession,
    *,
    is_contacted: Optional[bool] = None,
    preferred_course: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[datetime] = None,
    page: int = 1,
    limit: int = 20,
) -> Tuple[List[ContactFormSubmission], int]:
    """Return paginated contact form submissions with filters."""
    stmt = select(ContactFormSubmission).order_by(ContactFormSubmission.created_at.desc())
    
    # Apply filters
    if is_contacted is not None:
        stmt = stmt.where(ContactFormSubmission.is_contacted == is_contacted)
    if preferred_course:
        stmt = stmt.where(ContactFormSubmission.preferred_course == preferred_course)
    if search:
        search_pattern = f"%{search}%"
        stmt = stmt.where(
            or_(
                ContactFormSubmission.full_name.ilike(search_pattern),
                ContactFormSubmission.email.ilike(search_pattern),
                ContactFormSubmission.phone_number.ilike(search_pattern),
            )
        )
    if start_date:
        stmt = stmt.where(ContactFormSubmission.created_at >= start_date)
    
    # Get total count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_result = await db.execute(count_stmt)
    total = total_result.scalar_one()
    
    # Apply pagination
    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)
    
    result = await db.execute(stmt)
    submissions = list(result.scalars().all())
    
    return submissions, total


async def get_submission_by_id(db: AsyncSession, submission_id: UUID) -> Optional[ContactFormSubmission]:
    """Return a submission by ID if it exists."""
    stmt = select(ContactFormSubmission).where(ContactFormSubmission.id == submission_id)
    result = await db.execute(stmt)
    return result.scalars().first()


async def ensure_submission(db: AsyncSession, submission_id: UUID) -> ContactFormSubmission:
    """Return a submission by ID or raise 404."""
    submission = await get_submission_by_id(db, submission_id)
    if not submission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return submission


async def update_submission(
    db: AsyncSession,
    submission: ContactFormSubmission,
    updates: dict,
    user_id: Optional[UUID] = None,
) -> ContactFormSubmission:
    """Update a submission with the provided fields."""
    for key, value in updates.items():
        if key == "is_contacted" and value and not submission.is_contacted:
            # Mark as contacted
            submission.is_contacted = True
            submission.contacted_at = datetime.utcnow()
            if user_id:
                submission.contacted_by = user_id
        elif key == "notes":
            submission.notes = value
    
    await db.commit()
    await db.refresh(submission)
    
    logger.info("Updated submission %s", submission.id)
    return submission


async def delete_submission(db: AsyncSession, submission: ContactFormSubmission) -> None:
    """Permanently delete a submission (for spam)."""
    await db.delete(submission)
    await db.commit()
    
    logger.info("Deleted submission %s", submission.id)


async def get_statistics(
    db: AsyncSession,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> Dict:
    """Get contact form statistics."""
    stmt = select(ContactFormSubmission)
    
    if start_date:
        stmt = stmt.where(ContactFormSubmission.created_at >= start_date)
    if end_date:
        stmt = stmt.where(ContactFormSubmission.created_at <= end_date)
    
    result = await db.execute(stmt)
    submissions = list(result.scalars().all())
    
    # Calculate statistics
    total_submissions = len(submissions)
    contacted_count = sum(1 for s in submissions if s.is_contacted)
    pending_count = total_submissions - contacted_count
    
    # Group by course
    by_course = {}
    for submission in submissions:
        course = submission.preferred_course
        by_course[course] = by_course.get(course, 0) + 1
    
    return {
        "total_submissions": total_submissions,
        "by_course": by_course,
        "contacted_count": contacted_count,
        "pending_count": pending_count,
    }

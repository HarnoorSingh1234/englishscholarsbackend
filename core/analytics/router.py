"""API routes for analytics and statistics."""

import logging
from typing import Optional
from uuid import UUID

from core.analytics import schemas, service
from database import get_db
from dependencies.auth import get_current_user_required
from fastapi import APIRouter, Depends, HTTPException, Query, status
from models import SectionType
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stats", tags=["Statistics & Analytics"])


# ==========================================
# student ANALYTICS ROUTES
# ==========================================

@router.get("/student/dashboard", response_model=schemas.StudentDashboardResponse)
async def get_student_dashboard(
    student_id: Optional[UUID] = Query(None, description="Student ID (admin/teacher can specify, student sees own)"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get student dashboard statistics.
    
    **Access:** student (own data), teacher/admin (any student)
    """
    # Determine target student ID
    if student_id is None:
        student_id = UUID(current_user["sub"])
    else:
        # Only admin/teacher can view other students
        if current_user.get("role") not in ["admin", "teacher"]:
            if str(student_id) != current_user["sub"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You can only view your own dashboard",
                )
    
    stats = await service.get_student_dashboard(db, student_id)
    return stats


@router.get("/student/progress", response_model=schemas.StudentProgressResponse)
async def get_student_progress(
    student_id: Optional[UUID] = Query(None, description="Student ID"),
    period: str = Query("all_time", description="Time period: last_7_days, last_30_days, last_90_days, all_time"),
    section_type: Optional[SectionType] = Query(None, description="Filter by section type"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get student progress over time with trend analysis.
    
    **Access:** student (own data), teacher/admin (any student)
    """
    if student_id is None:
        student_id = UUID(current_user["sub"])
    else:
        if current_user.get("role") not in ["admin", "teacher"]:
            if str(student_id) != current_user["sub"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You can only view your own progress",
                )
    
    progress = await service.get_student_progress(db, student_id, period, section_type)
    return progress


# ==========================================
# teacher ANALYTICS ROUTES
# ==========================================

@router.get("/teacher/dashboard", response_model=schemas.TeacherDashboardResponse)
async def get_teacher_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get teacher dashboard with pending work and class overview.
    
    **Access:** teacher, admin
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only teachers and admins can access this",
        )
    
    teacher_id = UUID(current_user["sub"])
    stats = await service.get_teacher_dashboard(db, teacher_id)
    return stats


@router.get("/teacher/grading-queue", response_model=schemas.GradingQueueResponse)
async def get_grading_queue(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get list of submissions awaiting manual grading.
    
    **Access:** teacher, admin
    """
    if current_user.get("role") not in ["admin", "teacher"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only teachers and admins can access this",
        )
    
    teacher_id = UUID(current_user["sub"])
    queue = await service.get_grading_queue(db, teacher_id)
    return queue


# ==========================================
# admin ANALYTICS ROUTES
# ==========================================

@router.get("/admin/overview", response_model=schemas.AdminOverviewResponse)
async def get_admin_overview(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user_required),
):
    """
    Get platform-wide overview statistics.
    
    **Access:** admin only
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access platform statistics",
        )
    
    stats = await service.get_admin_overview(db)
    return stats

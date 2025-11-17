"""Service layer for analytics and statistics calculations."""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from models import (
    Answer,
    Question,
    SectionType,
    TestAssignment,
    TestAttempt,
    User,
)
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


# ==========================================
# student ANALYTICS
# ==========================================

async def get_student_dashboard(
    db: AsyncSession,
    student_id: UUID,
) -> Dict[str, Any]:
    """Get student dashboard statistics."""
    
    # Get all test attempts for the student
    attempts_stmt = select(TestAttempt).where(
        and_(
            TestAttempt.student_id == student_id,
            TestAttempt.is_graded == True
        )
    ).order_by(TestAttempt.submitted_at)
    
    attempts_result = await db.execute(attempts_stmt)
    attempts = list(attempts_result.scalars().all())
    
    # Calculate overall band score
    if attempts:
        overall_band_score = sum(a.band_score for a in attempts if a.band_score) / len([a for a in attempts if a.band_score])
    else:
        overall_band_score = None
    
    # Get total assignments
    assignments_stmt = select(func.count()).select_from(TestAssignment).where(
        TestAssignment.student_id == student_id
    )
    total_assigned_result = await db.execute(assignments_stmt)
    total_assigned = total_assigned_result.scalar_one()
    
    # Calculate streak
    streak = await _calculate_streak(db, student_id)
    
    # Get last test info
    last_test_date = attempts[-1].submitted_at if attempts else None
    last_test_score = attempts[-1].band_score if attempts else None
    
    # Section breakdown (placeholder - would need to join with section_scores)
    section_breakdown = {}
    
    # Weak areas (placeholder - would analyze answers by question type)
    weak_areas = []
    
    # Improvement rate (compare first 3 vs last 3 tests)
    improvement_rate = None
    if len(attempts) >= 6:
        first_three_avg = sum(a.band_score for a in attempts[:3] if a.band_score) / 3
        last_three_avg = sum(a.band_score for a in attempts[-3:] if a.band_score) / 3
        improvement_rate = ((last_three_avg - first_three_avg) / first_three_avg) * 100 if first_three_avg > 0 else None
    
    return {
        "overall_band_score": overall_band_score,
        "total_tests_completed": len(attempts),
        "total_tests_assigned": total_assigned,
        "current_streak": streak,
        "last_test_date": last_test_date,
        "last_test_score": last_test_score,
        "section_breakdown": section_breakdown,
        "weak_areas": weak_areas,
        "improvement_rate": improvement_rate,
    }


async def _calculate_streak(db: AsyncSession, student_id: UUID) -> int:
    """Calculate consecutive days with test activity."""
    stmt = select(func.date(TestAttempt.submitted_at)).where(
        TestAttempt.student_id == student_id
    ).distinct().order_by(func.date(TestAttempt.submitted_at).desc())
    
    result = await db.execute(stmt)
    dates = [row[0] for row in result.all()]
    
    if not dates:
        return 0
    
    streak = 1
    for i in range(len(dates) - 1):
        if (dates[i] - dates[i + 1]).days == 1:
            streak += 1
        else:
            break
    
    return streak


async def get_student_progress(
    db: AsyncSession,
    student_id: UUID,
    period: str = "all_time",
    section_type: Optional[SectionType] = None,
) -> Dict[str, Any]:
    """Get student progress over time."""
    
    # Calculate date range based on period
    now = datetime.utcnow()
    if period == "last_7_days":
        start_date = now - timedelta(days=7)
    elif period == "last_30_days":
        start_date = now - timedelta(days=30)
    elif period == "last_90_days":
        start_date = now - timedelta(days=90)
    else:
        start_date = None
    
    # Build query
    stmt = select(TestAttempt).where(
        and_(
            TestAttempt.student_id == student_id,
            TestAttempt.is_graded == True,
            TestAttempt.band_score.isnot(None)
        )
    ).order_by(TestAttempt.submitted_at)
    
    if start_date:
        stmt = stmt.where(TestAttempt.submitted_at >= start_date)
    
    result = await db.execute(stmt)
    attempts = list(result.scalars().all())
    
    # Prepare chart data
    labels = [a.submitted_at.strftime("%b %d") for a in attempts]
    scores = [float(a.band_score) for a in attempts]
    
    # Find best and worst
    best_score = max(scores) if scores else None
    best_index = scores.index(best_score) if best_score else None
    worst_score = min(scores) if scores else None
    worst_index = scores.index(worst_score) if worst_score else None
    
    # Calculate average
    average_score = sum(scores) / len(scores) if scores else None
    
    return {
        "attempts": [
            {
                "date": a.submitted_at,
                "band_score": float(a.band_score),
                "test_id": str(a.assignment.test_id) if a.assignment else None,
            }
            for a in attempts
        ],
        "trend_data": {
            "labels": labels,
            "datasets": [{"label": "Band Score", "data": scores}]
        },
        "best_score": best_score,
        "best_score_date": attempts[best_index].submitted_at if best_index is not None else None,
        "worst_score": worst_score,
        "worst_score_date": attempts[worst_index].submitted_at if worst_index is not None else None,
        "average_score": average_score,
        "comparison_to_previous": None,  # Would calculate period-over-period change
    }


# ==========================================
# teacher ANALYTICS
# ==========================================

async def get_teacher_dashboard(
    db: AsyncSession,
    teacher_id: UUID,
) -> Dict[str, Any]:
    """Get teacher dashboard statistics."""
    
    # Count students
    students_stmt = select(func.count(func.distinct(TestAssignment.student_id))).where(
        TestAssignment.assigned_by == teacher_id
    )
    students_result = await db.execute(students_stmt)
    total_students = students_result.scalar_one()
    
    # Pending grading count
    pending_stmt = select(func.count()).select_from(Answer).join(
        TestAttempt, Answer.attempt_id == TestAttempt.id
    ).join(
        TestAssignment, TestAttempt.assignment_id == TestAssignment.id
    ).where(
        and_(
            TestAssignment.assigned_by == teacher_id,
            Answer.teacher_score.is_(None),
            Answer.is_correct.is_(None)
        )
    )
    pending_result = await db.execute(pending_stmt)
    pending_count = pending_result.scalar_one()
    
    # Tests assigned this week
    week_ago = datetime.utcnow() - timedelta(days=7)
    week_stmt = select(func.count()).select_from(TestAssignment).where(
        and_(
            TestAssignment.assigned_by == teacher_id,
            TestAssignment.assigned_at >= week_ago
        )
    )
    week_result = await db.execute(week_stmt)
    tests_this_week = week_result.scalar_one()
    
    # Tests assigned this month
    month_ago = datetime.utcnow() - timedelta(days=30)
    month_stmt = select(func.count()).select_from(TestAssignment).where(
        and_(
            TestAssignment.assigned_by == teacher_id,
            TestAssignment.assigned_at >= month_ago
        )
    )
    month_result = await db.execute(month_stmt)
    tests_this_month = month_result.scalar_one()
    
    # Average class performance
    avg_stmt = select(func.avg(TestAttempt.band_score)).select_from(TestAttempt).join(
        TestAssignment, TestAttempt.assignment_id == TestAssignment.id
    ).where(
        and_(
            TestAssignment.assigned_by == teacher_id,
            TestAttempt.is_graded == True
        )
    )
    avg_result = await db.execute(avg_stmt)
    avg_performance = avg_result.scalar_one()
    
    return {
        "total_students": total_students,
        "pending_grading_count": pending_count,
        "tests_assigned_this_week": tests_this_week,
        "tests_assigned_this_month": tests_this_month,
        "average_class_performance": float(avg_performance) if avg_performance else None,
        "recent_submissions": [],
        "upcoming_deadlines": [],
        "students_needing_attention": [],
    }


async def get_grading_queue(
    db: AsyncSession,
    teacher_id: UUID,
) -> Dict[str, Any]:
    """Get pending grading items for teacher."""
    
    # Query answers that need manual grading
    stmt = select(Answer, Question, TestAttempt, User).join(
        Question, Answer.question_id == Question.id
    ).join(
        TestAttempt, Answer.attempt_id == TestAttempt.id
    ).join(
        User, TestAttempt.student_id == User.id
    ).join(
        TestAssignment, TestAttempt.assignment_id == TestAssignment.id
    ).where(
        and_(
            TestAssignment.assigned_by == teacher_id,
            Answer.teacher_score.is_(None),
            or_(
                Question.question_type == "ESSAY",
                Question.question_type == "LETTER",
                Question.question_type == "SPEAKING_RESPONSE"
            )
        )
    ).order_by(TestAttempt.submitted_at)
    
    result = await db.execute(stmt)
    items = result.all()
    
    # Group by type
    writing_task1 = []
    writing_task2 = []
    speaking = []
    
    for answer, question, attempt, user in items:
        days_waiting = (datetime.utcnow() - attempt.submitted_at).days
        
        item = {
            "answer_id": str(answer.id),
            "student_id": str(user.id),
            "student_name": f"{user.first_name} {user.last_name}" if user.first_name else user.email,
            "test_title": "Test",  # Would need to join with test
            "section_type": "writing",  # Would get from passage
            "question_text": question.question_text[:100],
            "answer_text": answer.answer_text[:200] if answer.answer_text else "",
            "submitted_at": attempt.submitted_at,
            "days_waiting": days_waiting,
            "is_urgent": days_waiting > 3,
        }
        
        if question.question_type == "ESSAY":
            writing_task2.append(item)
        elif question.question_type == "LETTER":
            writing_task1.append(item)
        else:
            speaking.append(item)
    
    return {
        "writing_task1": writing_task1,
        "writing_task2": writing_task2,
        "speaking": speaking,
        "total_pending": len(items),
    }


# ==========================================
# admin ANALYTICS
# ==========================================

async def get_admin_overview(db: AsyncSession) -> Dict[str, Any]:
    """Get platform-wide overview statistics."""
    
    # Users by role
    role_stmt = select(User.role, func.count()).group_by(User.role)
    role_result = await db.execute(role_stmt)
    users_by_role = {str(role): count for role, count in role_result.all()}
    
    # Platform activity
    from models import Passage, Test
    
    passages_count_stmt = select(func.count()).select_from(Passage)
    passages_result = await db.execute(passages_count_stmt)
    total_passages = passages_result.scalar_one()
    
    tests_count_stmt = select(func.count()).select_from(Test)
    tests_result = await db.execute(tests_count_stmt)
    total_tests = tests_result.scalar_one()
    
    attempts_count_stmt = select(func.count()).select_from(TestAttempt)
    attempts_result = await db.execute(attempts_count_stmt)
    total_attempts = attempts_result.scalar_one()
    
    # Engagement metrics
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    dau_stmt = select(func.count(func.distinct(TestAttempt.student_id))).where(
        TestAttempt.created_at >= day_ago
    )
    dau_result = await db.execute(dau_stmt)
    daily_active = dau_result.scalar_one()
    
    wau_stmt = select(func.count(func.distinct(TestAttempt.student_id))).where(
        TestAttempt.created_at >= week_ago
    )
    wau_result = await db.execute(wau_stmt)
    weekly_active = wau_result.scalar_one()
    
    mau_stmt = select(func.count(func.distinct(TestAttempt.student_id))).where(
        TestAttempt.created_at >= month_ago
    )
    mau_result = await db.execute(mau_stmt)
    monthly_active = mau_result.scalar_one()
    
    return {
        "users_by_role": users_by_role,
        "platform_activity": {
            "total_passages": total_passages,
            "total_tests": total_tests,
            "total_attempts_all_time": total_attempts,
        },
        "engagement_metrics": {
            "daily_active_users": daily_active,
            "weekly_active_users": weekly_active,
            "monthly_active_users": monthly_active,
        },
        "content_metrics": {
            "passages": total_passages,
            "tests": total_tests,
        },
    }

"""Schemas for analytics and statistics."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ChartDataset(BaseModel):
    """Schema for chart dataset."""
    label: str
    data: List[float]


class ChartData(BaseModel):
    """Schema for chart visualization data."""
    labels: List[str]
    datasets: List[ChartDataset]


class StudentDashboardResponse(BaseModel):
    """Schema for student dashboard statistics."""
    overall_band_score: Optional[float] = None
    total_tests_completed: int
    total_tests_assigned: int
    current_streak: int
    last_test_date: Optional[datetime] = None
    last_test_score: Optional[float] = None
    section_breakdown: Dict[str, float]
    weak_areas: List[Dict[str, Any]]
    improvement_rate: Optional[float] = None


class StudentProgressResponse(BaseModel):
    """Schema for student progress over time."""
    attempts: List[Dict[str, Any]]
    trend_data: ChartData
    best_score: Optional[float] = None
    best_score_date: Optional[datetime] = None
    worst_score: Optional[float] = None
    worst_score_date: Optional[datetime] = None
    average_score: Optional[float] = None
    comparison_to_previous: Optional[float] = None


class SectionBreakdownResponse(BaseModel):
    """Schema for section-specific analysis."""
    total_questions: int
    correct_answers: int
    accuracy_percentage: float
    accuracy_by_question_type: Dict[str, float]
    average_time_per_question: Optional[float] = None
    common_mistakes: List[Dict[str, Any]]
    recommended_practice: List[str]


class TestHistoryItem(BaseModel):
    """Schema for single test attempt in history."""
    attempt_id: UUID
    test_title: str
    test_level: Optional[str] = None
    submitted_at: datetime
    overall_band_score: Optional[float] = None
    section_scores: Dict[str, float]
    is_graded: bool


class TestHistoryResponse(BaseModel):
    """Schema for paginated test history."""
    history: List[TestHistoryItem]
    total: int
    page: int
    limit: int


class TeacherDashboardResponse(BaseModel):
    """Schema for teacher dashboard statistics."""
    total_students: int
    pending_grading_count: int
    tests_assigned_this_week: int
    tests_assigned_this_month: int
    average_class_performance: Optional[float] = None
    recent_submissions: List[Dict[str, Any]]
    upcoming_deadlines: List[Dict[str, Any]]
    students_needing_attention: List[Dict[str, Any]]


class StudentPerformanceItem(BaseModel):
    """Schema for student performance summary."""
    student_id: UUID
    student_name: str
    email: str
    tests_completed: int
    tests_assigned: int
    average_band_score: Optional[float] = None
    last_activity: Optional[datetime] = None
    performance_trend: str  # "improving", "stable", "declining"
    at_risk: bool


class StudentPerformanceListResponse(BaseModel):
    """Schema for teacher's student list."""
    students: List[StudentPerformanceItem]
    total: int


class GradingQueueItem(BaseModel):
    """Schema for grading queue item."""
    answer_id: UUID
    student_id: UUID
    student_name: str
    test_title: str
    section_type: str
    question_text: str
    answer_text: str
    submitted_at: datetime
    days_waiting: int
    is_urgent: bool


class GradingQueueResponse(BaseModel):
    """Schema for grading queue."""
    writing_task1: List[GradingQueueItem]
    writing_task2: List[GradingQueueItem]
    speaking: List[GradingQueueItem]
    total_pending: int


class ClassPerformanceResponse(BaseModel):
    """Schema for class performance statistics."""
    class_average: Optional[float] = None
    median_score: Optional[float] = None
    distribution: Dict[str, int]  # "5.0-5.5": 3, "6.0-6.5": 5, etc.
    section_averages: Dict[str, float]
    top_performers: List[Dict[str, Any]]
    bottom_performers: List[Dict[str, Any]]
    challenging_questions: List[Dict[str, Any]]
    statistics: Dict[str, float]  # mean, median, std_dev, etc.


class AdminOverviewResponse(BaseModel):
    """Schema for admin platform overview."""
    users_by_role: Dict[str, int]
    platform_activity: Dict[str, int]
    engagement_metrics: Dict[str, int]
    content_metrics: Dict[str, int]


class EngagementResponse(BaseModel):
    """Schema for engagement analytics."""
    login_frequency: ChartData
    test_completion_rate: float
    average_completion_time: Optional[float] = None
    dropout_analysis: Dict[str, Any]
    peak_activity_times: Dict[str, Any]
    cohort_retention: Dict[str, float]
    churn_rate: float
    activation_rate: float


class ContentPerformanceResponse(BaseModel):
    """Schema for content performance analytics."""
    most_assigned_tests: List[Dict[str, Any]]
    completion_rates: List[Dict[str, Any]]
    difficulty_validation: Dict[str, Dict[str, float]]
    question_quality: Dict[str, List[Dict[str, Any]]]


class TeacherPerformanceItem(BaseModel):
    """Schema for teacher performance metrics."""
    teacher_id: UUID
    teacher_name: str
    students_managed: int
    tests_assigned: int
    tests_per_student: float
    average_grading_time: Optional[float] = None
    student_success_rate: float


class TeacherPerformanceResponse(BaseModel):
    """Schema for teacher performance analytics."""
    teachers: List[TeacherPerformanceItem]
    total: int


class StatisticsMetadata(BaseModel):
    """Metadata for statistics response."""
    period: Optional[str] = None
    calculated_at: datetime = Field(default_factory=datetime.utcnow)
    filters_applied: Dict[str, Any] = Field(default_factory=dict)


class StatisticsResponse(BaseModel):
    """Generic statistics response wrapper."""
    success: bool = True
    data: Dict[str, Any]
    metadata: StatisticsMetadata

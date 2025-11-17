"""Additional database models for IELTS test platform."""

import uuid

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from models import Base, QuestionType, SectionType


class Passage(Base):
    """Individual section content (Reading/Listening/Writing/Speaking prompt)"""
    __tablename__ = "passages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Metadata
    title = Column(String(500), nullable=False, index=True)
    section_type = Column(Enum(SectionType), nullable=False, index=True)
    difficulty = Column(String(50), nullable=True)  # "band_5", "band_7", etc.
    
    # Content
    content = Column(Text, nullable=False)
    instructions = Column(Text, nullable=True)
    word_count = Column(Integer, nullable=True)
    
    # Media (for listening/speaking)
    audio_url = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Integer, nullable=True)
    
    # Timing
    time_limit_minutes = Column(Integer, nullable=True)
    
    # Metadata
    tags = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    questions = relationship("Question", back_populates="passage", cascade="all, delete-orphan")
    test_sections = relationship("TestSection", back_populates="passage")


class Question(Base):
    """Questions for each passage"""
    __tablename__ = "questions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    passage_id = Column(UUID(as_uuid=True), ForeignKey("passages.id", ondelete="CASCADE"), nullable=False)
    
    question_number = Column(Integer, nullable=False)
    question_type = Column(Enum(QuestionType), nullable=False)
    question_text = Column(Text, nullable=False)
    
    # For MCQ/auto-gradable questions
    options = Column(JSON, nullable=True)  # ["A", "B", "C", "D"]
    correct_answer = Column(JSON, nullable=True)  # Answer key
    
    # Points
    points = Column(Float, default=1.0)
    
    # Manual grading criteria (for writing/speaking)
    grading_rubric = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    passage = relationship("Passage", back_populates="questions")


class Test(Base):
    """Complete IELTS test or practice section"""
    __tablename__ = "tests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    title = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Test type
    is_full_test = Column(Boolean, default=False)  # True = full IELTS, False = section practice
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    sections = relationship("TestSection", back_populates="test", cascade="all, delete-orphan")
    assignments = relationship("TestAssignment", back_populates="test")


class TestSection(Base):
    """Link tests to passages (one test can have multiple sections)"""
    __tablename__ = "test_sections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id = Column(UUID(as_uuid=True), ForeignKey("tests.id", ondelete="CASCADE"), nullable=False)
    passage_id = Column(UUID(as_uuid=True), ForeignKey("passages.id"), nullable=False)
    
    section_order = Column(Integer, nullable=False)  # Order in the test
    
    # Relationships
    test = relationship("Test", back_populates="sections")
    passage = relationship("Passage", back_populates="test_sections")


class TestAssignment(Base):
    """Assign tests to students"""
    __tablename__ = "test_assignments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id = Column(UUID(as_uuid=True), ForeignKey("tests.id"), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Timing
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())
    due_date = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    test = relationship("Test", back_populates="assignments")
    attempt = relationship("TestAttempt", back_populates="assignment", uselist=False)


class TestAttempt(Base):
    """Student's test attempt"""
    __tablename__ = "test_attempts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("test_assignments.id"), unique=True, nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Timing
    started_at = Column(DateTime(timezone=True), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    time_taken_seconds = Column(Integer, nullable=True)
    
    # Overall scoring
    total_score = Column(Float, default=0.0)
    max_score = Column(Float, nullable=False)
    band_score = Column(Float, nullable=True)  # Overall IELTS band
    
    # Status
    is_graded = Column(Boolean, default=False)
    graded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    graded_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    assignment = relationship("TestAssignment", back_populates="attempt")
    answers = relationship("Answer", back_populates="attempt", cascade="all, delete-orphan")
    section_scores = relationship("SectionScore", back_populates="attempt", cascade="all, delete-orphan")


class Answer(Base):
    """Student's answer to a question"""
    __tablename__ = "answers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id = Column(UUID(as_uuid=True), ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False)
    question_id = Column(UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False)
    
    # Answer content
    answer_text = Column(Text, nullable=True)  # For text answers
    selected_option = Column(String(10), nullable=True)  # For MCQ
    
    # Grading
    is_correct = Column(Boolean, nullable=True)  # Auto-graded
    points_earned = Column(Float, default=0.0)
    max_points = Column(Float, nullable=False)
    
    # Manual grading (for writing/speaking)
    teacher_score = Column(Float, nullable=True)
    teacher_feedback = Column(Text, nullable=True)
    graded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    attempt = relationship("TestAttempt", back_populates="answers")


class SectionScore(Base):
    """Track scores by section (Reading, Writing, Listening, Speaking)"""
    __tablename__ = "section_scores"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id = Column(UUID(as_uuid=True), ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False)
    
    section_type = Column(Enum(SectionType), nullable=False)
    score = Column(Float, nullable=False)
    max_score = Column(Float, nullable=False)
    band_score = Column(Float, nullable=True)  # Section-specific band
    
    # Relationships
    attempt = relationship("TestAttempt", back_populates="section_scores")

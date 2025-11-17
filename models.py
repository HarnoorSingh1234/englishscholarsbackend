"""Database models for the EnglishScholars backend."""

import enum
import uuid

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

# ==========================================
# ENUMS
# ==========================================

class UserRole(str, enum.Enum):
    """User role types for RBAC"""
    user = "user"
    student = "student"
    teacher = "teacher"
    admin = "admin"

class SectionType(str, enum.Enum):
    """IELTS section types"""
    READING = "reading"
    WRITING = "writing"
    LISTENING = "listening"
    SPEAKING = "speaking"

class QuestionType(str, enum.Enum):
    """Question types for auto and manual grading"""
    # Reading/Listening (auto-gradable)
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE_NOT_GIVEN = "true_false_not_given"
    MATCHING_HEADINGS = "matching_headings"
    FILL_IN_BLANKS = "fill_in_blanks"
    SHORT_ANSWER = "short_answer"
    
    # Writing/Speaking (manual grading)
    ESSAY = "essay"
    LETTER = "letter"
    SPEAKING_RESPONSE = "speaking_response"

class DifficultyLevel(str, enum.Enum):
    """Difficulty levels for passages"""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"

# ==========================================
# user MODELS
# ==========================================

class User(Base):
    """User account with role-based access control"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workos_id = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(320), unique=True, nullable=False, index=True)
    
    # ✅ Add first_name and last_name here
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    
    role = Column(Enum(UserRole), nullable=False, default=UserRole.user, index=True)
    
    student_access_granted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    student_access_expires_at = Column(DateTime(timezone=True), nullable=True)
    
    avatar_key = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    created_passages = relationship("Passage", foreign_keys="Passage.created_by", back_populates="creator")
    created_tests = relationship("Test", foreign_keys="Test.created_by", back_populates="creator")
    created_test_levels = relationship("TestLevel", foreign_keys="TestLevel.created_by", back_populates="creator")
    assigned_tests_as_student = relationship("TestAssignment", foreign_keys="TestAssignment.student_id", back_populates="student")
    assigned_tests_as_teacher = relationship("TestAssignment", foreign_keys="TestAssignment.assigned_by", back_populates="teacher")
    test_attempts = relationship("TestAttempt", foreign_keys="TestAttempt.student_id", back_populates="student")

    def __repr__(self) -> str:
        return f"User(id={self.id}, email={self.email}, role={self.role.value})"

class UserProfile(Base):
    """Separate user profile table storing personal and contact data."""
    __tablename__ = "usertable"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True, index=True)

    # ✅ Remove first_name/last_name from here (now in User table)
    display_name = Column(String(255), nullable=True)

    address_line1 = Column(String(512), nullable=True)
    address_line2 = Column(String(512), nullable=True)
    city = Column(String(255), nullable=True)
    state = Column(String(255), nullable=True)
    country = Column(String(255), nullable=True)
    postal_code = Column(String(50), nullable=True)

    phone_number = Column(String(50), nullable=True)
    notes = Column(Text, nullable=True)

    avatar_key = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", backref="profile", uselist=False)

    def __repr__(self) -> str:
        return f"UserProfile(id={self.id}, user_id={self.user_id}, display_name={self.display_name})"

# ==========================================
# TEST LEVEL TABLE (NEW)
# ==========================================

class TestLevel(Base):
    """Flexible test level categories (Easy, Medium, Hard, PYQ, etc.)"""
    __tablename__ = "test_levels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Level details
    name = Column(String(100), unique=True, nullable=False, index=True)  # "Easy", "Medium", "Hard", "PYQ", "Mock Test"
    slug = Column(String(100), unique=True, nullable=False, index=True)  # "easy", "medium", "hard", "pyq"
    description = Column(Text, nullable=True)
    
    # Display order
    display_order = Column(Integer, default=0)  # For sorting in UI
    
    # Color for UI (optional)
    color_code = Column(String(7), nullable=True)  # "#4CAF50" for easy, "#FF5722" for hard
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    
    # Authorship
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_test_levels")
    tests = relationship("Test", back_populates="test_level")

    def __repr__(self) -> str:
        return f"TestLevel(id={self.id}, name={self.name}, slug={self.slug})"

# ==========================================
# CONTENT MODELS (PASSAGES & QUESTIONS)
# ==========================================

class Passage(Base):
    """Individual IELTS section content (Reading/Listening/Writing/Speaking prompt)"""
    __tablename__ = "passages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Metadata
    title = Column(String(500), nullable=False, index=True)
    section_type = Column(Enum(SectionType), nullable=False, index=True)
    difficulty = Column(Enum(DifficultyLevel), nullable=True, index=True)  # Easy, Medium, Hard
    
    # Content
    content = Column(Text, nullable=False)
    instructions = Column(Text, nullable=True)
    word_count = Column(Integer, nullable=True)
    
    # Timing
    time_limit_minutes = Column(Integer, nullable=True)
    
    # Metadata
    tags = Column(JSON, default=list)  # ["academic", "environment", "technology"]
    topic_category = Column(String(255), nullable=True)  # "Science", "History", etc.
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    
    # Authorship
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_passages")
    questions = relationship("Question", back_populates="passage", cascade="all, delete-orphan")
    test_sections = relationship("TestSection", back_populates="passage")

    def __repr__(self) -> str:
        return f"Passage(id={self.id}, title={self.title}, section={self.section_type.value})"

class Question(Base):
    """Questions for each passage"""
    __tablename__ = "questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    passage_id = Column(UUID(as_uuid=True), ForeignKey("passages.id", ondelete="CASCADE"), nullable=False, index=True)
    
    question_number = Column(Integer, nullable=False)
    question_type = Column(Enum(QuestionType), nullable=False)
    question_text = Column(Text, nullable=False)
    
    # For MCQ/auto-gradable questions
    options = Column(JSON, nullable=True)  # ["A", "B", "C", "D"]
    correct_answer = Column(JSON, nullable=True)  # Answer key
    
    # Points
    points = Column(Float, default=1.0, nullable=False)
    
    # Manual grading criteria (for writing/speaking)
    grading_rubric = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    passage = relationship("Passage", back_populates="questions")
    answers = relationship("Answer", back_populates="question")

    def __repr__(self) -> str:
        return f"Question(id={self.id}, passage_id={self.passage_id}, type={self.question_type.value})"

# ==========================================
# TEST MODELS
# ==========================================

class Test(Base):
    """Complete IELTS test or practice section"""
    __tablename__ = "tests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    title = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Test type
    is_full_test = Column(Boolean, default=False)  # True = full IELTS (all 4 sections), False = section practice
    
    # Test level (Easy, Medium, Hard, PYQ, etc.)
    test_level_id = Column(UUID(as_uuid=True), ForeignKey("test_levels.id"), nullable=True, index=True)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    
    # Authorship
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_tests")
    test_level = relationship("TestLevel", back_populates="tests")
    sections = relationship("TestSection", back_populates="test", cascade="all, delete-orphan")
    assignments = relationship("TestAssignment", back_populates="test")

    def __repr__(self) -> str:
        return f"Test(id={self.id}, title={self.title}, full_test={self.is_full_test})"

class TestSection(Base):
    """Link tests to passages (one test can have multiple sections)"""
    __tablename__ = "test_sections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id = Column(UUID(as_uuid=True), ForeignKey("tests.id", ondelete="CASCADE"), nullable=False, index=True)
    passage_id = Column(UUID(as_uuid=True), ForeignKey("passages.id"), nullable=False, index=True)
    
    section_order = Column(Integer, nullable=False)
    
    # Relationships
    test = relationship("Test", back_populates="sections")
    passage = relationship("Passage", back_populates="test_sections")

    def __repr__(self) -> str:
        return f"TestSection(test_id={self.test_id}, passage_id={self.passage_id}, order={self.section_order})"

# ==========================================
# ASSIGNMENT & ATTEMPT MODELS
# ==========================================

class TestAssignment(Base):
    """Assign tests to students"""
    __tablename__ = "test_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id = Column(UUID(as_uuid=True), ForeignKey("tests.id"), nullable=False, index=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Timing
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    due_date = Column(DateTime(timezone=True), nullable=True)
    
    # Status
    is_completed = Column(Boolean, default=False, index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    test = relationship("Test", back_populates="assignments")
    student = relationship("User", foreign_keys=[student_id], back_populates="assigned_tests_as_student")
    teacher = relationship("User", foreign_keys=[assigned_by], back_populates="assigned_tests_as_teacher")
    attempt = relationship("TestAttempt", back_populates="assignment", uselist=False)

    def __repr__(self) -> str:
        return f"TestAssignment(id={self.id}, test_id={self.test_id}, student_id={self.student_id})"

class TestAttempt(Base):
    """Student's test attempt"""
    __tablename__ = "test_attempts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("test_assignments.id"), unique=True, nullable=False, index=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    # Timing
    started_at = Column(DateTime(timezone=True), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    time_taken_seconds = Column(Integer, nullable=True)
    
    # Overall scoring
    total_score = Column(Float, default=0.0)
    max_score = Column(Float, nullable=False)
    band_score = Column(Float, nullable=True)
    
    # Grading status
    is_graded = Column(Boolean, default=False, index=True)
    graded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    graded_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    assignment = relationship("TestAssignment", back_populates="attempt")
    student = relationship("User", foreign_keys=[student_id], back_populates="test_attempts")
    grader = relationship("User", foreign_keys=[graded_by])
    answers = relationship("Answer", back_populates="attempt", cascade="all, delete-orphan")
    section_scores = relationship("SectionScore", back_populates="attempt", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"TestAttempt(id={self.id}, student_id={self.student_id}, band={self.band_score})"

# ==========================================
# ANSWER & GRADING MODELS
# ==========================================

class Answer(Base):
    """Student's answer to a question"""
    __tablename__ = "answers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id = Column(UUID(as_uuid=True), ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False, index=True)
    
    # Answer content
    answer_text = Column(Text, nullable=True)
    selected_option = Column(String(255), nullable=True)
    
    # Auto-grading
    is_correct = Column(Boolean, nullable=True)
    points_earned = Column(Float, default=0.0)
    max_points = Column(Float, nullable=False)
    
    # Manual grading
    teacher_score = Column(Float, nullable=True)
    teacher_feedback = Column(Text, nullable=True)
    graded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    graded_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    attempt = relationship("TestAttempt", back_populates="answers")
    question = relationship("Question", back_populates="answers")
    grader = relationship("User", foreign_keys=[graded_by])

    def __repr__(self) -> str:
        return f"Answer(id={self.id}, question_id={self.question_id}, score={self.points_earned}/{self.max_points})"

class SectionScore(Base):
    """Track scores by IELTS section (Reading, Writing, Listening, Speaking)"""
    __tablename__ = "section_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id = Column(UUID(as_uuid=True), ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    
    section_type = Column(Enum(SectionType), nullable=False)
    score = Column(Float, nullable=False)
    max_score = Column(Float, nullable=False)
    band_score = Column(Float, nullable=True)
    
    # Relationships
    attempt = relationship("TestAttempt", back_populates="section_scores")

    def __repr__(self) -> str:
        return f"SectionScore(section={self.section_type.value}, band={self.band_score})"

# ==========================================
# HOMEPAGE & CONTACT FORM MODELS
# ==========================================

class HomepageResult(Base):
    """Featured test results for homepage display"""
    __tablename__ = "homepage_results"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    attempt_id = Column(UUID(as_uuid=True), ForeignKey("test_attempts.id"), nullable=False, unique=True, index=True)
    
    # Display settings
    display_order = Column(Integer, default=0, index=True)
    custom_title = Column(String(255), nullable=True)
    custom_description = Column(Text, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    
    # Metadata
    added_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    attempt = relationship("TestAttempt")
    added_by_user = relationship("User", foreign_keys=[added_by])

    def __repr__(self) -> str:
        return f"HomepageResult(id={self.id}, attempt_id={self.attempt_id}, order={self.display_order})"

class ContactFormSubmission(Base):
    """Contact form submissions from homepage"""
    __tablename__ = "contact_form_submissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Form fields
    full_name = Column(String(255), nullable=False, index=True)
    phone_number = Column(String(50), nullable=False)
    email = Column(String(320), nullable=False, index=True)
    preferred_course = Column(String(255), nullable=False, index=True)
    # Valid values: "IELTS Comprehensive Training", "Spoken English Mastery", 
    #               "English Grammar Foundation", "Business English Professional", 
    #               "Not Sure (Need Guidance)"
    
    # Follow-up tracking
    is_contacted = Column(Boolean, default=False, index=True)
    contacted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    contacted_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    contacted_by_user = relationship("User", foreign_keys=[contacted_by])

    def __repr__(self) -> str:
        return f"ContactFormSubmission(id={self.id}, name={self.full_name}, course={self.preferred_course})"

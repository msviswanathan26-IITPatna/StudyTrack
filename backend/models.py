"""SQLAlchemy ORM models: Student, Course (one Course row = one enrollment),
and Note (persistent study notes searchable via the AI Helper)."""

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .database import Base


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    age = Column(Integer, nullable=False)

    # student.courses -> list of this student's enrollments
    courses = relationship(
        "Course", back_populates="student", cascade="all, delete-orphan"
    )


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        # Database-level guarantee that credits stay between 1 and 6 inclusive.
        CheckConstraint("credits >= 1 AND credits <= 6", name="ck_courses_credits_range"),
    )

    id = Column(Integer, primary_key=True, index=True)
    course_name = Column(String, nullable=False)
    credits = Column(Integer, nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    # course.student -> the owning student
    student = relationship("Student", back_populates="courses")


class Note(Base):
    """A saved study note. Persistent (unlike the old hardcoded 5-note demo
    list), so the AI Helper's semantic search can run over real content
    students actually add."""

    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # JSON-encoded Gemini embedding vector, cached so search doesn't have to
    # re-call the API for every note on every search. NULL when no
    # GEMINI_API_KEY is configured, or when the embed call hasn't succeeded
    # yet - lazily backfilled the first time this note is searched.
    embedding = Column(Text, nullable=True)

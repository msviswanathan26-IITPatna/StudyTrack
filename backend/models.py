"""SQLAlchemy ORM models: Student and Course (one Course row = one enrollment)."""

from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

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

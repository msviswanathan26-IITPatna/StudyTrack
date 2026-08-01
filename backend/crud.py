"""All database operations live here - routes never touch the session directly."""

from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models, schemas


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------
def get_students(db: Session, min_age: Optional[int] = None) -> List[models.Student]:
    query = db.query(models.Student)
    if min_age is not None:
        query = query.filter(models.Student.age >= min_age)
    return query.all()


def get_student(db: Session, student_id: int) -> Optional[models.Student]:
    return db.query(models.Student).filter(models.Student.id == student_id).first()


def get_student_by_email(db: Session, email: str) -> Optional[models.Student]:
    return db.query(models.Student).filter(models.Student.email == email).first()


def create_student(db: Session, student: schemas.StudentCreate) -> models.Student:
    db_student = models.Student(
        name=student.name, email=student.email, age=student.age
    )
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student


def update_student(
    db: Session, db_student: models.Student, updates: schemas.StudentUpdate
) -> models.Student:
    # exclude_unset=True -> only fields actually sent in the PATCH body change.
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(db_student, field, value)
    db.commit()
    db.refresh(db_student)
    return db_student


def delete_student(db: Session, db_student: models.Student) -> None:
    db.delete(db_student)
    db.commit()


def count_courses_for_student(db: Session, student_id: int) -> int:
    """Database aggregate (SELECT COUNT(*)) - NOT a Python-side len()."""
    return (
        db.query(func.count(models.Course.id))
        .filter(models.Course.student_id == student_id)
        .scalar()
    )


# ---------------------------------------------------------------------------
# Courses
# ---------------------------------------------------------------------------
def get_courses(db: Session) -> List[models.Course]:
    return db.query(models.Course).all()


def get_course(db: Session, course_id: int) -> Optional[models.Course]:
    return db.query(models.Course).filter(models.Course.id == course_id).first()


def create_course(db: Session, course: schemas.CourseCreate) -> models.Course:
    db_course = models.Course(
        course_name=course.course_name,
        credits=course.credits,
        student_id=course.student_id,
    )
    db.add(db_course)
    db.commit()
    db.refresh(db_course)
    return db_course


def update_course(
    db: Session, db_course: models.Course, updates: schemas.CourseUpdate
) -> models.Course:
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(db_course, field, value)
    db.commit()
    db.refresh(db_course)
    return db_course


def delete_course(db: Session, db_course: models.Course) -> None:
    db.delete(db_course)
    db.commit()


# ---------------------------------------------------------------------------
# Notes (persistent, searched by the AI Helper)
# ---------------------------------------------------------------------------
def get_notes(db: Session) -> List[models.Note]:
    return db.query(models.Note).order_by(models.Note.id).all()


def get_note(db: Session, note_id: int) -> Optional[models.Note]:
    return db.query(models.Note).filter(models.Note.id == note_id).first()


def create_note(db: Session, note: schemas.NoteCreate) -> models.Note:
    db_note = models.Note(text=note.text)
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


def delete_note(db: Session, db_note: models.Note) -> None:
    db.delete(db_note)
    db.commit()


def update_note_embedding(db: Session, db_note: models.Note, embedding_json: str) -> None:
    """Cache a note's Gemini embedding (already JSON-encoded by the caller)
    so future searches don't have to re-embed this note every time."""
    db_note.embedding = embedding_json
    db.commit()

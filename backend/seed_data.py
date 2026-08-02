"""Exact seed roster required by the assignment - do not modify."""

from sqlalchemy.orm import Session

from . import models

SEED_STUDENTS = [
    {"name": "Aditi Rao",     "email": "aditi.rao@example.com",     "age": 22},
    {"name": "Rohan Mehta",   "email": "rohan.mehta@example.com",   "age": 19},
    {"name": "Kavya Nair",    "email": "kavya.nair@example.com",    "age": 25},
    {"name": "Farhan Sheikh", "email": "farhan.sheikh@example.com", "age": 18},
    {"name": "Priya Iyer",    "email": "priya.iyer@example.com",    "age": 21},
    {"name": "Devansh Gupta", "email": "devansh.gupta@example.com", "age": 23},
    {"name": "Meera Joshi",   "email": "meera.joshi@example.com",   "age": 20},
    {"name": "Sameer Khan",   "email": "sameer.khan@example.com",   "age": 24},
]


def seed_if_empty(db: Session) -> None:
    """Insert the seed roster only when the Student table is currently empty."""
    if db.query(models.Student).count() > 0:
        return
    for record in SEED_STUDENTS:
        db.add(models.Student(**record))
    db.commit()


# The original 5 demo notes from the AI Helper's early mock mode. These now
# seed the persistent Note table so nothing is lost when the feature moved
# from a hardcoded in-memory list to real, student-addable notes.
SEED_NOTES = [
    "Binary search requires a sorted array and repeatedly halves the search range using a midpoint comparison.",
    "Insertion sort builds a sorted list one element at a time by shifting larger elements to the right.",
    "FastAPI uses Pydantic models to validate request bodies and automatically generates Swagger documentation.",
    "SQL joins combine rows from two tables using a matching column, such as inner join, left join, and full join.",
    "Prompt engineering structures a task, context, constraints, and desired output format to guide an LLM's response.",
]


def seed_notes_if_empty(db: Session) -> None:
    """Insert the original 5 demo notes only when the Note table is empty."""
    if db.query(models.Note).count() > 0:
        return
    for text in SEED_NOTES:
        db.add(models.Note(text=text))
    db.commit()

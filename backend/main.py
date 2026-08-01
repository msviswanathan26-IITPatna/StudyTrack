"""StudyTrack - FastAPI app: roster CRUD + algorithms engine + AI assistant.

Run mode: SINGLE-PROCESS (documented in README). The frontend/ directory is
mounted as static files after all API routes, so http://localhost:8000/
serves the dashboard and every fetch() in app.js uses a relative path that
hits this same server.
"""

import os
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import ai_service, algorithms, crud, models, schemas
from .database import Base, SessionLocal, engine
from .seed_data import seed_if_empty, seed_notes_if_empty

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="StudyTrack",
    description="Study management platform: roster CRUD, hand-rolled algorithms, AI assistant.",
    version="1.0.0",
)

# CORS: explicitly allow the local frontend dev origin. Never a wildcard.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# DB-session dependency (yield: opened before the route body, closed after)
# ---------------------------------------------------------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def seed_on_startup():
    """Seed the exact roster from seed_data.py the first time the app starts
    against an empty database."""
    db = SessionLocal()
    try:
        seed_if_empty(db)
        seed_notes_if_empty(db)
    finally:
        db.close()


def _student_to_dict(student: models.Student) -> dict:
    return {
        "id": student.id,
        "name": student.name,
        "email": student.email,
        "age": student.age,
    }


# ---------------------------------------------------------------------------
# Part 2 - algorithm endpoints (declared BEFORE /students/{student_id} so the
# literal paths "sorted", "search", "report" are not captured as path params)
# ---------------------------------------------------------------------------
@app.get("/students/sorted", tags=["algorithms"])
def get_students_sorted(by: str = "age", db: Session = Depends(get_db)):
    """Hand-written Insertion Sort over the live roster (by 'age' or 'name')."""
    if by not in ("age", "name"):
        raise HTTPException(status_code=422, detail="'by' must be 'age' or 'name'")
    students = [_student_to_dict(s) for s in crud.get_students(db)]
    algorithms.insertion_sort_by_field(students, by)  # sorts in place
    return students


@app.get("/students/search", tags=["algorithms"])
def search_student_by_name(name: str, db: Session = Depends(get_db)):
    """Hand-written iterative Binary Search over a name-sorted copy of the roster."""
    students = [_student_to_dict(s) for s in crud.get_students(db)]
    # Only the pre-sort may use the built-in sorted(); the search is hand-written.
    sorted_by_name = sorted(students, key=lambda s: s["name"])
    result = algorithms.binary_search_by_name(sorted_by_name, name)
    if result == -1:
        raise HTTPException(status_code=404, detail=f"No student named '{name}'")
    return result


@app.get("/students/report", tags=["algorithms"])
def roster_report(min_age: int = 21, db: Session = Depends(get_db)):
    """Formatted roster report + count of students meeting the minimum age."""
    students = [_student_to_dict(s) for s in crud.get_students(db)]
    return {
        "report": algorithms.format_roster_report(students),
        "count_meeting_min_age": algorithms.count_students_meeting_min_age(
            students, min_age
        ),
    }


# ---------------------------------------------------------------------------
# Part 1 - Student CRUD
# ---------------------------------------------------------------------------
@app.post(
    "/students/", response_model=schemas.StudentRead, status_code=201, tags=["students"]
)
def create_student(student: schemas.StudentCreate, db: Session = Depends(get_db)):
    if crud.get_student_by_email(db, student.email):
        raise HTTPException(status_code=409, detail="A student with this email already exists")
    try:
        return crud.create_student(db, student)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A student with this email already exists")


@app.get("/students/", response_model=List[schemas.StudentRead], tags=["students"])
def list_students(
    min_age: Optional[int] = Query(default=None), db: Session = Depends(get_db)
):
    return crud.get_students(db, min_age=min_age)


@app.get(
    "/students/{student_id}", response_model=schemas.StudentRead, tags=["students"]
)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = crud.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@app.get("/students/{student_id}/course-count", tags=["students"])
def student_course_count(student_id: int, db: Session = Depends(get_db)):
    """Course count computed with a SQL aggregate (func.count), not Python len()."""
    if crud.get_student(db, student_id) is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return {
        "student_id": student_id,
        "course_count": crud.count_courses_for_student(db, student_id),
    }


@app.patch(
    "/students/{student_id}", response_model=schemas.StudentRead, tags=["students"]
)
def update_student(
    student_id: int, updates: schemas.StudentUpdate, db: Session = Depends(get_db)
):
    student = crud.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    try:
        return crud.update_student(db, student, updates)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A student with this email already exists")


@app.delete("/students/{student_id}", status_code=204, tags=["students"])
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = crud.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    crud.delete_student(db, student)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Part 1 - Course CRUD (each Course row is one enrollment)
# ---------------------------------------------------------------------------
@app.post(
    "/courses/", response_model=schemas.CourseRead, status_code=201, tags=["courses"]
)
def create_course(course: schemas.CourseCreate, db: Session = Depends(get_db)):
    if crud.get_student(db, course.student_id) is None:
        raise HTTPException(status_code=404, detail="Student not found for this enrollment")
    return crud.create_course(db, course)


@app.get("/courses/", response_model=List[schemas.CourseRead], tags=["courses"])
def list_courses(db: Session = Depends(get_db)):
    return crud.get_courses(db)


@app.get("/courses/{course_id}", response_model=schemas.CourseRead, tags=["courses"])
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = crud.get_course(db, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@app.patch("/courses/{course_id}", response_model=schemas.CourseRead, tags=["courses"])
def update_course(
    course_id: int, updates: schemas.CourseUpdate, db: Session = Depends(get_db)
):
    course = crud.get_course(db, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    if updates.student_id is not None and crud.get_student(db, updates.student_id) is None:
        raise HTTPException(status_code=404, detail="Student not found for this enrollment")
    return crud.update_course(db, course, updates)


@app.delete("/courses/{course_id}", status_code=204, tags=["courses"])
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = crud.get_course(db, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    crud.delete_course(db, course)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Part 3 - AI assistant endpoints
# ---------------------------------------------------------------------------
@app.post(
    "/assistant/summarize", response_model=schemas.SummarizeResponse, tags=["assistant"]
)
def summarize(payload: schemas.SummarizeRequest):
    """Deterministic mock summarizer - fixed JSON shape, zero network access."""
    return ai_service.summarize_notes(payload.text)


@app.get("/assistant/search", tags=["assistant"])
def assistant_search(query: str = "", db: Session = Depends(get_db)):
    """Semantic search over every persisted Note: hand-rolled TF-IDF vectors
    + cosine similarity. Vocabulary is rebuilt from live notes on every
    call, so newly saved notes are searchable immediately - not limited to
    a fixed word list or a fixed demo set."""
    notes = [{"id": n.id, "text": n.text} for n in crud.get_notes(db)]
    return ai_service.search_notes_dynamic(query, notes)


# ---------------------------------------------------------------------------
# Notes CRUD - persistent study notes searched by the AI Helper above.
# ---------------------------------------------------------------------------
@app.post("/notes/", response_model=schemas.NoteRead, status_code=201, tags=["notes"])
def create_note(note: schemas.NoteCreate, db: Session = Depends(get_db)):
    return crud.create_note(db, note)


@app.get("/notes/", response_model=List[schemas.NoteRead], tags=["notes"])
def list_notes(db: Session = Depends(get_db)):
    return crud.get_notes(db)


@app.delete("/notes/{note_id}", status_code=204, tags=["notes"])
def delete_note(note_id: int, db: Session = Depends(get_db)):
    note = crud.get_note(db, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    crud.delete_note(db, note)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Static frontend mount - MUST come after all API routes.
# ---------------------------------------------------------------------------
FRONTEND_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend"
)
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="static")

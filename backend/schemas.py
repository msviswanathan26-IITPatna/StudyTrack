"""Pydantic request/response schemas for StudyTrack."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------------------------------------------------------------------------
# Student schemas
# ---------------------------------------------------------------------------
class StudentBase(BaseModel):
    name: str
    # age must be strictly positive (rejects 0 and negatives with a 422).
    age: int = Field(gt=0)
    email: str

    @field_validator("email")
    @classmethod
    def email_must_contain_at(cls, value: str) -> str:
        """Custom validator: reject any email string without an '@' character."""
        if "@" not in value:
            raise ValueError("email must contain an '@' character")
        return value


class StudentCreate(StudentBase):
    """Body for POST /students/."""


class StudentUpdate(BaseModel):
    """Body for PATCH /students/{id} - every field optional (partial update)."""

    name: Optional[str] = None
    email: Optional[str] = None
    age: Optional[int] = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def email_must_contain_at(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and "@" not in value:
            raise ValueError("email must contain an '@' character")
        return value


class StudentRead(StudentBase):
    """Response shape - built directly from the ORM object."""

    id: int
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Course schemas
# ---------------------------------------------------------------------------
class CourseBase(BaseModel):
    course_name: str
    # Pydantic-level guarantee mirroring the DB CHECK constraint (1..6).
    credits: int = Field(ge=1, le=6)
    student_id: int


class CourseCreate(CourseBase):
    """Body for POST /courses/."""


class CourseUpdate(BaseModel):
    """Body for PATCH /courses/{id} - every field optional (partial update)."""

    course_name: Optional[str] = None
    credits: Optional[int] = Field(default=None, ge=1, le=6)
    student_id: Optional[int] = None


class CourseRead(CourseBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# AI assistant schemas
# ---------------------------------------------------------------------------
class SummarizeRequest(BaseModel):
    text: str


class SummarizeResponse(BaseModel):
    topic: str
    key_points: List[str]
    difficulty: str


# ---------------------------------------------------------------------------
# Note schemas (persistent notes searched by the AI Helper)
# ---------------------------------------------------------------------------
class NoteCreate(BaseModel):
    text: str

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("note text cannot be empty")
        return value


class NoteRead(BaseModel):
    id: int
    text: str
    model_config = ConfigDict(from_attributes=True)


class NoteSearchResult(NoteRead):
    score: float

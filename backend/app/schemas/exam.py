
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ExamCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: str | None = None
    grade: int = Field(..., ge=1, le=12)
    duration: int = Field(..., gt=0)

    multiple_choice_count: int = Field(default=0, ge=0)
    true_false_count: int = Field(default=0, ge=0)
    short_answer_count: int = Field(default=0, ge=0)

    topics: list[str] = Field(default_factory=list)
    difficulties: list[str] = Field(default_factory=list)


class ExamUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    duration: int | None = Field(default=None, gt=0)


class ExamQuestionAdd(BaseModel):
    question_id: str


class ExamQuestionReorder(BaseModel):
    question_ids: list[str]


class ExamResponse(BaseModel):
    id: str
    title: str
    description: str | None = None
    grade: int
    duration: int
    total_score: float = 10.0
    question_count: int
    created_by: str
    status: Literal["draft", "published"]
    created_at: datetime | None = None
    published_at: datetime | None = None

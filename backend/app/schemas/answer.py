
from pydantic import BaseModel, Field


class AnswerCreate(BaseModel):
    question_id: str
    student_answer: str | dict


class AnswerResponse(BaseModel):
    attempt_id: str
    question_id: str
    student_answer: str | dict
    score: float | None = None
    is_correct: bool | None = None

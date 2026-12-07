
from pydantic import BaseModel


class AttemptResponse(BaseModel):
    assignment_id: str
    exam_id: str
    student_id: str
    status: str
    started_at: str
    expires_at: str
    submitted_at: str | None = None
    total_score: float | None = None

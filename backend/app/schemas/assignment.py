from datetime import datetime, timezone

from pydantic import BaseModel, Field, model_validator


class AssignmentCreate(BaseModel):
    title: str = Field(..., min_length=1)
    exam_id: str
    class_ids: list[str] = Field(..., min_length=1)

    start_at: datetime
    due_at: datetime

    @model_validator(mode="after")
    def validate_assignment(self):
        if self.due_at <= self.start_at:
            raise ValueError("Hạn nộp phải sau thời gian bắt đầu!")

        if not self.start_at.tzinfo or not self.due_at.tzinfo:
            raise ValueError("Thời gian phải có múi giờ!")

        if len(self.class_ids) != len(set(self.class_ids)):
            raise ValueError("Danh sách lớp không được trùng lặp!")

        return self


class AssignmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    start_at: datetime | None = None
    due_at: datetime | None = None

    @model_validator(mode="after")
    def validate_dates(self):
        for value in (self.start_at, self.due_at):
            if value is not None and value.tzinfo is None:
                raise ValueError("Thời gian phải có múi giờ!")
        return self
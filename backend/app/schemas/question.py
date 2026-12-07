from typing import Optional, Union

from pydantic import BaseModel, Field


class QuestionUpdate(BaseModel):
    # Nội dung câu hỏi và metadata.
    content: Optional[str] = None
    grade: Optional[int] = Field(default=None, ge=1, le=12)
    topic: Optional[str] = None
    difficulty: Optional[str] = None

    # Nội dung lựa chọn của câu trắc nghiệm.
    option_a: Optional[str] = None
    option_b: Optional[str] = None
    option_c: Optional[str] = None
    option_d: Optional[str] = None

    # Nội dung các mệnh đề đúng/sai.
    statement_a: Optional[str] = None
    statement_b: Optional[str] = None
    statement_c: Optional[str] = None
    statement_d: Optional[str] = None

    # Đáp án được tách riêng và chỉ cập nhật vào question_answer_keys.
    correct_answer: Optional[str] = None
    answer_a: Optional[bool] = None
    answer_b: Optional[bool] = None
    answer_c: Optional[bool] = None
    answer_d: Optional[bool] = None
    accepted_answers: Optional[Union[list[str], str]] = None

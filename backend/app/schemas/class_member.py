from pydantic import BaseModel
from typing import Optional


class ClassMemberCreate(BaseModel):
    class_id: str
    user_id: str


class ClassMemberResponse(BaseModel):
    id: str
    class_id: str
    user_id: str
    joined_at: Optional[str] = None
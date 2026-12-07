from pydantic import BaseModel
from typing import Optional


class ClassCreate(BaseModel):
    name: str
    description: Optional[str] = None


class ClassUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
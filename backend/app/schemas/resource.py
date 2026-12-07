from pydantic import BaseModel
from typing import Any


class ResourceCreate(BaseModel):
    data: dict[str, Any]


class ResourceUpdate(BaseModel):
    data: dict[str, Any]
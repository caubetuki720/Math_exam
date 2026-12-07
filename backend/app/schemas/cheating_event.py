from typing import Any, Literal
from pydantic import BaseModel, Field


EventType = Literal[
    "tab_hidden",
    "window_blur",
    "fullscreen_exit",
    "marker_missing",
    "copy_attempt",
]


class CheatingEventItem(BaseModel):
    event_id: str = Field(min_length=8, max_length=80)
    event_type: EventType
    client_timestamp: str | None = Field(default=None, max_length=50)
    details: dict[str, Any] = Field(default_factory=dict)


class CheatingEventBatch(BaseModel):
    events: list[CheatingEventItem] = Field(min_length=1, max_length=20)

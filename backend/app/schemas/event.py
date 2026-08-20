from pydantic import BaseModel, field_validator

from app.models.user_event import EVENT_TYPES


class EventCreate(BaseModel):
    item_id: str
    event_type: str

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, v: str) -> str:
        if v not in EVENT_TYPES:
            raise ValueError(f"event_type must be one of {EVENT_TYPES}")
        return v


class EventOut(BaseModel):
    id: str
    user_id: str
    item_id: str
    event_type: str
    status: str = "queued"

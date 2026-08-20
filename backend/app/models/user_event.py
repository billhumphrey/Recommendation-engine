from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import relationship

from app.database.session import Base

EVENT_TYPES = ("view", "click", "like", "save", "purchase")

# Implicit-feedback weights used by the collaborative filtering model.
EVENT_WEIGHTS = {
    "view": 1.0,
    "click": 2.0,
    "like": 3.0,
    "save": 4.0,
    "purchase": 5.0,
}


class UserEvent(Base):
    __tablename__ = "user_events"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    item_id = Column(String(36), ForeignKey("items.id"), nullable=False, index=True)
    event_type = Column(String(20), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    user = relationship("User", back_populates="events")

    __table_args__ = (
        Index("ix_user_events_user_created", "user_id", "created_at"),
        Index("ix_user_events_item_type", "item_id", "event_type"),
    )

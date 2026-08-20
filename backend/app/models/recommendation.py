from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Index, String

from app.database.session import Base


class Recommendation(Base):
    """
    Persisted snapshot of the last recommendation set served to a user.
    Primarily used by analytics/A-B tracking; live serving goes through
    the Redis cache, not this table.
    """
    __tablename__ = "recommendations"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    item_id = Column(String(36), nullable=False, index=True)
    score = Column(Float, nullable=False)
    reason = Column(String(500), nullable=False, default="")
    algorithm_variant = Column(String(50), nullable=False, default="hybrid")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_recommendations_user_created", "user_id", "created_at"),
    )

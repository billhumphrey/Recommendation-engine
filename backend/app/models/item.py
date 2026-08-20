from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Index, String, Text

from app.database.session import Base


class Item(Base):
    __tablename__ = "items"

    id = Column(String(36), primary_key=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False, default="")
    category = Column(String(100), nullable=False, index=True)
    tags = Column(String(1000), nullable=False, default="")  # comma-separated
    popularity = Column(Float, nullable=False, default=0.0, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_items_category_popularity", "category", "popularity"),
    )

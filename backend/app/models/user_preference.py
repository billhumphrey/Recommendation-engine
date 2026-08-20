from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.orm import relationship

from app.database.session import Base


class UserPreference(Base):
    __tablename__ = "user_preferences"

    user_id = Column(String(36), ForeignKey("users.id"), primary_key=True)
    preferred_categories = Column(String(500), nullable=False, default="")  # comma-separated
    preferred_tags = Column(String(1000), nullable=False, default="")  # comma-separated

    user = relationship("User", back_populates="preferences")

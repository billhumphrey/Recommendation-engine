from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from app.database.session import Base


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String(36), primary_key=True)
    name = Column(String(255), nullable=False, unique=True)
    variant_a_name = Column(String(50), nullable=False, default="A")
    variant_b_name = Column(String(50), nullable=False, default="B")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ExperimentAssignment(Base):
    __tablename__ = "experiment_assignments"

    id = Column(String(36), primary_key=True)
    experiment_id = Column(String(36), nullable=False, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    variant = Column(String(50), nullable=False)
    impressions = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

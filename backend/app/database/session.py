"""
SQLAlchemy engine/session setup. Tests override DATABASE_URL to point at
sqlite/local postgres, so nothing here is hardcoded beyond the default.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings

settings = get_settings()

engine_kwargs = {"pool_pre_ping": True}
connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    if ":memory:" in settings.database_url:
        # In-memory sqlite normally gives each connection its own empty DB;
        # StaticPool forces every connection to share the same one, which is
        # what tests need (create tables once, use everywhere).
        engine_kwargs["poolclass"] = StaticPool

engine = create_engine(settings.database_url, connect_args=connect_args, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

import os
import sys
import uuid

import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ.setdefault("REDIS_URL", "redis://localhost:9999/0")  # intentionally unreachable -> in-memory cache fallback

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.database.session import Base, SessionLocal, engine
from app.models.item import Item
from app.models.user import User
from app.services.security import hash_password


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def sample_items(db_session):
    items = [
        Item(id=str(uuid.uuid4()), title="Intro to Python", description="Learn python basics for beginners",
             category="Software Engineering", tags="python,backend,beginner", popularity=50.0),
        Item(id=str(uuid.uuid4()), title="Advanced Python APIs", description="Build backend apis with python",
             category="Software Engineering", tags="python,apis,advanced", popularity=30.0),
        Item(id=str(uuid.uuid4()), title="React for Beginners", description="Learn react and modern web development",
             category="Web Development", tags="react,javascript,beginner", popularity=80.0),
        Item(id=str(uuid.uuid4()), title="Data Visualization with Pandas", description="Visualize data using pandas",
             category="Data Science", tags="pandas,visualization,data", popularity=20.0),
    ]
    db_session.add_all(items)
    db_session.commit()
    return items


@pytest.fixture()
def sample_user(db_session):
    user = User(id=str(uuid.uuid4()), email="test@example.com", hashed_password=hash_password("password123"))
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture()
def api_client(db_session):
    from app.main import app
    return TestClient(app)

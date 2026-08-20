"""
Loads data/items.json, data/users.json, data/events.json into whatever
database DATABASE_URL points at. Used for local dev and for the
evaluation/benchmark scripts.

Usage: DATABASE_URL=sqlite:///./dev.db python scripts/seed_db.py
"""
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from datetime import datetime

from app.database.session import Base, engine, SessionLocal
from app.models.item import Item
from app.models.user import User
from app.models.user_event import UserEvent
from app.services.security import hash_password


def load_json(path):
    with open(path) as f:
        return json.load(f)


def main():
    base_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    items = load_json(os.path.join(base_dir, "items.json"))
    users = load_json(os.path.join(base_dir, "users.json"))
    events = load_json(os.path.join(base_dir, "events.json"))

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.bulk_save_objects([
            Item(id=i["id"], title=i["title"], description=i["description"], category=i["category"],
                 tags=i["tags"], popularity=i["popularity"],
                 created_at=datetime.fromisoformat(i["created_at"]))
            for i in items
        ])
        db.bulk_save_objects([
            User(id=u["id"], email=u["email"], hashed_password=hash_password("password123"))
            for u in users
        ])
        db.bulk_save_objects([
            UserEvent(id=e["id"], user_id=e["user_id"], item_id=e["item_id"], event_type=e["event_type"],
                      created_at=datetime.fromisoformat(e["created_at"]))
            for e in events
        ])
        db.commit()
        print(f"Seeded {len(items)} items, {len(users)} users, {len(events)} events.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

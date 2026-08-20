"""
Consumes the Redis Stream of user events and applies the real-time update
pipeline described in spec section 7:

  Redis Stream -> Event Worker -> Update User Profile -> Invalidate cache

Run standalone with:  python -m app.workers.event_worker
"""
import json
import time

from app.core.config import get_settings
from app.database.session import SessionLocal
from app.events.producer import get_redis_client
from app.models.item import Item
from app.models.user_preference import UserPreference
from app.services.cache import invalidate_user_cache

settings = get_settings()


def _ensure_consumer_group(client):
    try:
        client.xgroup_create(settings.events_stream_name, settings.events_consumer_group, id="0", mkstream=True)
    except Exception:
        pass  # group already exists


def _update_user_profile(db, user_id: str, item_id: str) -> None:
    item = db.query(Item).filter(Item.id == item_id).first()
    if item is None:
        return
    pref = db.query(UserPreference).filter(UserPreference.user_id == user_id).first()
    if pref is None:
        pref = UserPreference(user_id=user_id, preferred_categories="", preferred_tags="")
        db.add(pref)

    categories = set(filter(None, pref.preferred_categories.split(",")))
    categories.add(item.category)
    pref.preferred_categories = ",".join(sorted(categories))

    tags = set(filter(None, pref.preferred_tags.split(",")))
    tags.update(t for t in item.tags.split(",") if t)
    pref.preferred_tags = ",".join(sorted(tags))

    db.commit()


def process_one_batch(consumer_name: str = "worker-1", block_ms: int = 2000, count: int = 20) -> int:
    client = get_redis_client()
    _ensure_consumer_group(client)

    resp = client.xreadgroup(
        settings.events_consumer_group, consumer_name,
        {settings.events_stream_name: ">"}, count=count, block=block_ms,
    )
    if not resp:
        return 0

    processed = 0
    db = SessionLocal()
    try:
        for _stream, messages in resp:
            for msg_id, fields in messages:
                payload = json.loads(fields["data"])
                _update_user_profile(db, payload["user_id"], payload["item_id"])
                invalidate_user_cache(payload["user_id"])
                client.xack(settings.events_stream_name, settings.events_consumer_group, msg_id)
                processed += 1
    finally:
        db.close()
    return processed


def run_forever():
    print("Event worker started, consuming from stream:", settings.events_stream_name)
    while True:
        n = process_one_batch()
        if n == 0:
            time.sleep(0.5)


if __name__ == "__main__":
    run_forever()

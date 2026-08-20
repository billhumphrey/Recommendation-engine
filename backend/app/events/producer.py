"""
Publishes user events onto a Redis Stream instead of doing recommendation
work inline on the request path (spec section 3/7) - keeps POST /events
fast and decouples ingestion from computation.
"""
import json

import redis

from app.core.config import get_settings

settings = get_settings()
_client: redis.Redis | None = None


def get_redis_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def publish_event(event_id: str, user_id: str, item_id: str, event_type: str) -> None:
    client = get_redis_client()
    payload = {
        "event_id": event_id,
        "user_id": user_id,
        "item_id": item_id,
        "event_type": event_type,
    }
    try:
        client.xadd(settings.events_stream_name, {"data": json.dumps(payload)})
    except Exception:
        # If Redis is briefly unavailable we still want the write to Postgres
        # (done synchronously by the caller) to succeed; the worker can be
        # re-run from the persisted event table if needed. We don't want a
        # transient cache/queue outage to take down event ingestion.
        pass

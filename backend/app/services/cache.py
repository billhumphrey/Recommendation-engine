"""
Thin wrapper around redis-py used for caching recommendation results.
Falls back to a no-op in-memory dict if Redis is unreachable, so unit
tests and local dev without Docker don't hard-fail.
"""
import json

import redis

from app.core.config import get_settings

settings = get_settings()

_fallback_store: dict[str, str] = {}


def _get_client():
    try:
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        return client
    except Exception:
        return None


_client = None


def get_client():
    global _client
    if _client is None:
        _client = _get_client()
    return _client


def cache_key_for_user(user_id: str) -> str:
    return f"recommendations:user:{user_id}"


def get_cached_recommendations(user_id: str) -> list | None:
    key = cache_key_for_user(user_id)
    client = get_client()
    if client is not None:
        raw = client.get(key)
    else:
        raw = _fallback_store.get(key)
    if raw is None:
        return None
    return json.loads(raw)


def set_cached_recommendations(user_id: str, recommendations: list, ttl_seconds: int | None = None) -> None:
    key = cache_key_for_user(user_id)
    ttl = ttl_seconds or settings.recommendation_cache_ttl_seconds
    raw = json.dumps(recommendations)
    client = get_client()
    if client is not None:
        client.setex(key, ttl, raw)
    else:
        _fallback_store[key] = raw


def invalidate_user_cache(user_id: str) -> None:
    key = cache_key_for_user(user_id)
    client = get_client()
    if client is not None:
        client.delete(key)
    else:
        _fallback_store.pop(key, None)

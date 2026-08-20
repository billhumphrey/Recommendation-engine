"""
Measures real latency/throughput against the seeded database - never
prints invented numbers. Run after `python scripts/seed_db.py`.

Usage:
    DATABASE_URL=sqlite:///./dev.db python -m ml.benchmarking.benchmark
"""
import os
import sys
import time
import statistics

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from app.database.session import SessionLocal
from app.models.user import User
from app.recommendation.hybrid import get_hybrid_recommendations
from app.services import cache


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    idx = min(int(len(values) * p), len(values) - 1)
    return values[idx]


def report(name: str, latencies_ms: list[float]):
    if not latencies_ms:
        print(f"{name}: no samples collected")
        return
    print(f"\n{name} (n={len(latencies_ms)})")
    print(f"  avg: {statistics.mean(latencies_ms):.2f} ms")
    print(f"  p50: {percentile(latencies_ms, 0.50):.2f} ms")
    print(f"  p95: {percentile(latencies_ms, 0.95):.2f} ms")
    print(f"  p99: {percentile(latencies_ms, 0.99):.2f} ms")


def benchmark_uncached_generation(db, users, n_samples: int = 50):
    latencies = []
    for user in users[:n_samples]:
        cache.invalidate_user_cache(user.id)
        start = time.perf_counter()
        get_hybrid_recommendations(db, user.id, limit=10)
        latencies.append((time.perf_counter() - start) * 1000)
    return latencies


def benchmark_cached_generation(db, users, n_samples: int = 50):
    latencies = []
    for user in users[:n_samples]:
        ranked = get_hybrid_recommendations(db, user.id, limit=10)
        cache.set_cached_recommendations(
            user.id,
            [{"item": {"id": r.item.id, "title": r.item.title, "description": r.item.description,
                       "category": r.item.category, "tags": r.item.tags.split(","),
                       "popularity": r.item.popularity, "created_at": r.item.created_at.isoformat()},
              "score": r.score, "reason": r.reason} for r in ranked],
        )
        start = time.perf_counter()
        cache.get_cached_recommendations(user.id)
        latencies.append((time.perf_counter() - start) * 1000)
    return latencies


def benchmark_event_ingestion_throughput(db, users, items, n_events: int = 200):
    import uuid
    from app.models.user_event import UserEvent
    start = time.perf_counter()
    for i in range(n_events):
        user = users[i % len(users)]
        item = items[i % len(items)]
        db.add(UserEvent(id=str(uuid.uuid4()), user_id=user.id, item_id=item.id, event_type="view"))
    db.commit()
    elapsed = time.perf_counter() - start
    return n_events / elapsed if elapsed > 0 else 0.0


def main():
    db = SessionLocal()
    try:
        from app.models.item import Item
        users = db.query(User).limit(60).all()
        items = db.query(Item).limit(200).all()

        if not users or not items:
            print("Database is empty - run scripts/seed_db.py first.")
            return

        uncached = benchmark_uncached_generation(db, users)
        report("Uncached recommendation generation", uncached)

        cached = benchmark_cached_generation(db, users)
        report("Cached recommendation lookup", cached)

        throughput = benchmark_event_ingestion_throughput(db, users, items)
        print(f"\nEvent ingestion throughput: {throughput:.1f} events/sec (direct DB write, no HTTP layer)")
    finally:
        db.close()


if __name__ == "__main__":
    main()

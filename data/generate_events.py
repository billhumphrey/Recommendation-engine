"""
Generates a synthetic user-event log against data/items.json and a set of
synthetic users, used for local dev, evaluation, and benchmarking without
needing real production traffic.

Usage:
    python data/generate_events.py --users 200 --out data/events.json
"""
import argparse
import json
import random
import uuid
from datetime import datetime, timedelta, timezone

EVENT_FUNNEL = ["view", "click", "like", "save", "purchase"]
# Roughly decreasing likelihood of continuing down the funnel - mimics real behavior.
FUNNEL_DROPOFF = [1.0, 0.5, 0.25, 0.15, 0.07]


def generate_users(n: int) -> list[dict]:
    return [{"id": str(uuid.uuid4()), "email": f"user{i}@example.com"} for i in range(n)]


def generate_events(items: list[dict], users: list[dict], events_per_user_avg: int, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    now = datetime.now(timezone.utc)
    events = []

    for user in users:
        # Each synthetic user has 1-3 preferred categories (simulates real taste concentration)
        preferred_categories = rng.sample(sorted({i["category"] for i in items}), k=rng.randint(1, 3))
        candidate_items = [i for i in items if i["category"] in preferred_categories]
        if not candidate_items:
            candidate_items = items

        n_events = max(1, int(rng.gauss(events_per_user_avg, events_per_user_avg / 3)))
        interacted_items = rng.sample(candidate_items, k=min(n_events, len(candidate_items)))

        for item in interacted_items:
            for step, event_type in enumerate(EVENT_FUNNEL):
                if rng.random() <= FUNNEL_DROPOFF[step]:
                    ts = now - timedelta(days=rng.randint(0, 60), hours=rng.randint(0, 23))
                    events.append({
                        "id": str(uuid.uuid4()),
                        "user_id": user["id"],
                        "item_id": item["id"],
                        "event_type": event_type,
                        "created_at": ts.isoformat(),
                    })
                else:
                    break
    return events


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--items", type=str, default="data/items.json")
    parser.add_argument("--users", type=int, default=200)
    parser.add_argument("--events-per-user", type=int, default=8)
    parser.add_argument("--out", type=str, default="data/events.json")
    parser.add_argument("--users-out", type=str, default="data/users.json")
    args = parser.parse_args()

    with open(args.items) as f:
        items = json.load(f)

    users = generate_users(args.users)
    events = generate_events(items, users, args.events_per_user)

    with open(args.out, "w") as f:
        json.dump(events, f, indent=2)
    with open(args.users_out, "w") as f:
        json.dump(users, f, indent=2)

    print(f"Wrote {len(events)} events for {len(users)} users to {args.out}")

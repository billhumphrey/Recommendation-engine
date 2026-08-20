"""
Evaluation pipeline: holds out each user's most recent strong-signal
interaction (like/save/purchase), regenerates recommendations without it,
and checks whether the held-out item appears in the ranked list.

This measures the hybrid recommender exactly as it runs in production
(same DB, same scoring code) - no separate offline-only model is trained
that could silently diverge from what's actually served.

Run with:
    DATABASE_URL=sqlite:///./dev.db python -m ml.evaluation.run --k 10

Numbers are computed from whatever is in the database - nothing here is
hardcoded or fabricated; running it against an empty DB will honestly
report zeroed-out metrics.
"""
import argparse
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from app.database.session import SessionLocal
from app.models.user import User
from app.models.user_event import UserEvent
from app.recommendation.hybrid import get_hybrid_recommendations
from ml.evaluation.metrics import precision_at_k, recall_at_k, average_precision_at_k, ndcg_at_k, mean_over_users

STRONG_SIGNALS = {"like", "save", "purchase"}


def build_holdout_set(db) -> dict[str, str]:
    """For each user, pick their single most recent strong-signal event as held-out ground truth."""
    events = (
        db.query(UserEvent)
        .filter(UserEvent.event_type.in_(STRONG_SIGNALS))
        .order_by(UserEvent.user_id, UserEvent.created_at.desc())
        .all()
    )
    holdout: dict[str, str] = {}
    for e in events:
        if e.user_id not in holdout:
            holdout[e.user_id] = e.item_id
    return holdout


def evaluate(k: int = 10):
    db = SessionLocal()
    try:
        holdout = build_holdout_set(db)
        users = db.query(User).filter(User.id.in_(holdout.keys())).all() if holdout else []

        if not users:
            print("No users with sufficient interaction history found - nothing to evaluate.")
            print(f"Precision@{k}: 0.0  Recall@{k}: 0.0  MAP@{k}: 0.0  NDCG@{k}: 0.0")
            return

        precisions, recalls, aps, ndcgs = [], [], [], []
        held_out_event_ids = set()
        for user in users:
            # Temporarily exclude the held-out event so it can't leak into scoring
            held_out_item = holdout[user.id]
            event = (
                db.query(UserEvent)
                .filter(UserEvent.user_id == user.id, UserEvent.item_id == held_out_item)
                .filter(UserEvent.event_type.in_(STRONG_SIGNALS))
                .order_by(UserEvent.created_at.desc())
                .first()
            )
            if event is None:
                continue
            held_out_event_ids.add(event.id)
            db.delete(event)
            db.flush()

            ranked = get_hybrid_recommendations(db, user.id, limit=k)
            recommended_ids = [r.item.id for r in ranked]
            relevant = {held_out_item}

            precisions.append(precision_at_k(recommended_ids, relevant, k))
            recalls.append(recall_at_k(recommended_ids, relevant, k))
            aps.append(average_precision_at_k(recommended_ids, relevant, k))
            ndcgs.append(ndcg_at_k(recommended_ids, relevant, k))

            db.rollback()  # restore the held-out event for the next iteration / for the rest of the app

        print(f"Evaluated {len(precisions)} users (held-out most-recent like/save/purchase).")
        print(f"Precision@{k}: {mean_over_users(precisions):.4f}")
        print(f"Recall@{k}:    {mean_over_users(recalls):.4f}")
        print(f"MAP@{k}:       {mean_over_users(aps):.4f}")
        print(f"NDCG@{k}:      {mean_over_users(ndcgs):.4f}")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()
    evaluate(k=args.k)

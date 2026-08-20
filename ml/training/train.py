"""
Offline training step: fits the TF-IDF content model and the item-item
collaborative similarity matrix against the current database, and reports
basic dataset statistics. The hybrid recommender itself rebuilds these
models on request (they're cheap enough at this catalog size - see
README "Scaling to 10M users" for what changes at larger scale), so this
script is primarily a validation/CI step and a place to persist model
artifacts if a future version wants to precompute rather than recompute.

Usage:
    DATABASE_URL=sqlite:///./dev.db python -m ml.training.train
"""
import os
import pickle
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from app.database.session import SessionLocal
from app.models.item import Item
from app.models.user_event import UserEvent
from app.recommendation.content_based import build_content_model
from app.recommendation.collaborative import build_collaborative_model

ARTIFACT_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


def main():
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    db = SessionLocal()
    try:
        items = db.query(Item).all()
        events = db.query(UserEvent).all()
        print(f"Training on {len(items)} items and {len(events)} events.")

        if not items:
            print("No items in database - run scripts/seed_db.py first.")
            return

        content_model = build_content_model(items)
        with open(os.path.join(ARTIFACT_DIR, "content_model.pkl"), "wb") as f:
            pickle.dump(content_model, f)
        print(f"Content model: {content_model.item_matrix.shape[0]} items, "
              f"{content_model.item_matrix.shape[1]} TF-IDF features")

        collab_model = build_collaborative_model(events)
        if collab_model:
            with open(os.path.join(ARTIFACT_DIR, "collaborative_model.pkl"), "wb") as f:
                pickle.dump(collab_model, f)
            print(f"Collaborative model: {len(collab_model.user_ids)} users, "
                  f"{len(collab_model.item_ids)} items with interactions")
        else:
            print("Collaborative model: skipped, no events yet.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

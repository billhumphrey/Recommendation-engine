"""
Item-based collaborative filtering on implicit feedback.

Why item-based, and why cosine similarity over a user-item matrix rather
than matrix factorization (SVD/ALS) for v1:
  - The catalog (thousands of items) is much smaller than it would need to
    be before item-item similarity becomes a bottleneck, and item-item
    similarity is far more stable than user-user (items don't change
    identity; users' taste drifts), so recommendations don't need to be
    fully recomputed every time a new user shows up.
  - It's simple to explain and debug: "people who interacted with X also
    interacted with Y" is a one-sentence justification for a recommendation.
  - It naturally supports both "user similarity" and "item similarity"
    (the spec's two required modes) from the same sparse matrix.
A move to ALS/SVD or a learned embedding model is the natural next step
once interaction volume justifies the added complexity - noted in the
README's future improvements section.
"""
from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.metrics.pairwise import cosine_similarity

from app.models.user_event import EVENT_WEIGHTS, UserEvent


@dataclass
class CollaborativeModel:
    user_ids: list[str]
    item_ids: list[str]
    user_index: dict[str, int]
    item_index: dict[str, int]
    user_item_matrix: csr_matrix
    item_similarity: np.ndarray


def build_collaborative_model(events: list[UserEvent]) -> CollaborativeModel | None:
    if not events:
        return None

    user_ids = sorted({e.user_id for e in events})
    item_ids = sorted({e.item_id for e in events})
    user_index = {uid: i for i, uid in enumerate(user_ids)}
    item_index = {iid: i for i, iid in enumerate(item_ids)}

    rows, cols, vals = [], [], []
    accum: dict[tuple[int, int], float] = {}
    for e in events:
        r, c = user_index[e.user_id], item_index[e.item_id]
        accum[(r, c)] = accum.get((r, c), 0.0) + EVENT_WEIGHTS.get(e.event_type, 1.0)
    for (r, c), v in accum.items():
        rows.append(r)
        cols.append(c)
        vals.append(v)

    matrix = csr_matrix((vals, (rows, cols)), shape=(len(user_ids), len(item_ids)))
    # Item-item similarity matrix: how alike are items based on who interacted with them
    item_sim = cosine_similarity(matrix.T)

    return CollaborativeModel(
        user_ids=user_ids,
        item_ids=item_ids,
        user_index=user_index,
        item_index=item_index,
        user_item_matrix=matrix,
        item_similarity=item_sim,
    )


def score_items_for_user(model: CollaborativeModel | None, user_id: str) -> dict[str, float]:
    """Score = weighted sum of similarity to items the user already interacted with."""
    if model is None or user_id not in model.user_index:
        return {}

    u_idx = model.user_index[user_id]
    user_row = model.user_item_matrix[u_idx].toarray().flatten()
    interacted_idx = np.nonzero(user_row)[0]
    if len(interacted_idx) == 0:
        return {}

    scores = np.zeros(len(model.item_ids))
    for idx in interacted_idx:
        scores += user_row[idx] * model.item_similarity[idx]

    max_score = scores.max() or 1.0
    scores = scores / max_score
    return {model.item_ids[i]: float(scores[i]) for i in range(len(model.item_ids))}


def similar_users(model: CollaborativeModel | None, user_id: str, top_k: int = 10) -> list[tuple[str, float]]:
    """Exposed for the 'user similarity' requirement / potential future user-based blending."""
    if model is None or user_id not in model.user_index:
        return []
    u_idx = model.user_index[user_id]
    user_sim = cosine_similarity(model.user_item_matrix[u_idx], model.user_item_matrix).flatten()
    ranked = sorted(
        ((model.user_ids[i], float(user_sim[i])) for i in range(len(model.user_ids)) if i != u_idx),
        key=lambda x: x[1],
        reverse=True,
    )
    return ranked[:top_k]

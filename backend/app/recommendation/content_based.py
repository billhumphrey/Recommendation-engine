"""
Content-based recommendations using TF-IDF over item title+description+tags.

We deliberately avoid embeddings/deep learning for v1 (per spec): TF-IDF is
fast to compute, needs no GPU/external model, and is easy to explain in an
interview ("cosine similarity between the user's interacted-item text
profile and every candidate item's text vector").
"""
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models.item import Item
from app.models.user_event import EVENT_WEIGHTS, UserEvent


def _item_text(item: Item) -> str:
    tags = item.tags.replace(",", " ")
    return f"{item.title} {item.title} {item.description} {tags} {tags}"


@dataclass
class ContentModel:
    vectorizer: TfidfVectorizer
    item_ids: list[str]
    item_matrix: np.ndarray


def build_content_model(items: list[Item]) -> ContentModel:
    texts = [_item_text(i) for i in items]
    vectorizer = TfidfVectorizer(max_features=5000, stop_words="english")
    matrix = vectorizer.fit_transform(texts)
    return ContentModel(vectorizer=vectorizer, item_ids=[i.id for i in items], item_matrix=matrix)


def score_items_for_user(
    model: ContentModel,
    user_events: list[UserEvent],
    items_by_id: dict[str, Item],
) -> dict[str, float]:
    """
    Build a weighted user text profile from items they've interacted with
    (weighted by implicit-feedback strength: purchase > save > like > ...),
    then score every catalog item by cosine similarity to that profile.
    """
    if not user_events:
        return {}

    idx_by_id = {iid: idx for idx, iid in enumerate(model.item_ids)}
    weighted_rows = []
    weights = []
    for ev in user_events:
        idx = idx_by_id.get(ev.item_id)
        if idx is None:
            continue
        weighted_rows.append(idx)
        weights.append(EVENT_WEIGHTS.get(ev.event_type, 1.0))

    if not weighted_rows:
        return {}

    weights_arr = np.array(weights).reshape(-1, 1)
    interacted_vectors = model.item_matrix[weighted_rows]
    # Weighted centroid of everything the user has touched = their "taste profile"
    user_profile = np.asarray(interacted_vectors.multiply(weights_arr).sum(axis=0))
    user_profile = user_profile / (weights_arr.sum() or 1.0)

    sims = cosine_similarity(user_profile, model.item_matrix).flatten()
    return {model.item_ids[i]: float(sims[i]) for i in range(len(model.item_ids))}

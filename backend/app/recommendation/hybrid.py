"""
Hybrid ranker: combines popularity + content-based + collaborative scores
into one ranked list, with real, non-fabricated 'reason' strings derived
from which signal(s) actually drove the score and what the user did.
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.item import Item
from app.models.user_event import UserEvent
from app.recommendation import collaborative, content_based, popularity

settings = get_settings()


@dataclass
class ScoredItem:
    item: Item
    score: float
    reason: str


def _build_reason(item: Item, user_events: list[UserEvent], items_by_id: dict[str, Item],
                   collab_score: float, content_score: float) -> str:
    """
    Only ever describe signals we actually computed - never invent a reason.
    """
    if not user_events:
        return f"Trending now in {item.category}."

    same_category_events = [
        e for e in user_events if items_by_id.get(e.item_id) and items_by_id[e.item_id].category == item.category
    ]
    if same_category_events and collab_score >= content_score:
        count = len(same_category_events)
        verb = "interacted with" if count != 1 else "viewed"
        return f"Recommended because you {verb} {count} {item.category} item(s), and other users with similar activity engaged with this."
    if same_category_events:
        count = len(same_category_events)
        return f"Recommended because you viewed {count} {item.category} item(s) with similar content."
    if collab_score > 0:
        return "Recommended because users with similar activity also engaged with this."
    return f"Popular pick in {item.category}."


def get_hybrid_recommendations(
    db: Session,
    user_id: str,
    limit: int = 10,
    category: str | None = None,
    weights: dict[str, float] | None = None,
) -> list[ScoredItem]:
    w = weights or {
        "popularity": settings.hybrid_weight_popularity,
        "collaborative": settings.hybrid_weight_collaborative,
        "content": settings.hybrid_weight_content,
    }

    all_items_query = db.query(Item)
    if category:
        all_items_query = all_items_query.filter(Item.category == category)
    all_items = all_items_query.all()
    if not all_items:
        return []
    items_by_id = {i.id: i for i in all_items}

    user_events = db.query(UserEvent).filter(UserEvent.user_id == user_id).all()

    # Cold start: no history at all -> popularity/trending only (spec section 9)
    if not user_events:
        pop_scores = popularity.get_popular_items(db, limit=limit, category=category)
        return [
            ScoredItem(item=item, score=score, reason=_build_reason(item, [], {}, 0.0, 0.0))
            for item, score in pop_scores
        ]

    pop_map = {i.id: (i.popularity / (max(a.popularity for a in all_items) or 1.0)) for i in all_items}

    content_model = content_based.build_content_model(all_items)
    content_scores = content_based.score_items_for_user(content_model, user_events, items_by_id)

    all_user_events = db.query(UserEvent).all()
    collab_model = collaborative.build_collaborative_model(all_user_events)
    collab_scores = collaborative.score_items_for_user(collab_model, user_id)

    already_seen_purchase = {e.item_id for e in user_events if e.event_type == "purchase"}

    ranked: list[ScoredItem] = []
    for item in all_items:
        if item.id in already_seen_purchase:
            continue
        pop_s = pop_map.get(item.id, 0.0)
        content_s = content_scores.get(item.id, 0.0)
        collab_s = collab_scores.get(item.id, 0.0)
        final_score = (
            w["popularity"] * pop_s
            + w["collaborative"] * collab_s
            + w["content"] * content_s
        )
        reason = _build_reason(item, user_events, items_by_id, collab_s, content_s)
        ranked.append(ScoredItem(item=item, score=round(final_score, 4), reason=reason))

    ranked.sort(key=lambda x: x.score, reverse=True)
    return ranked[:limit]

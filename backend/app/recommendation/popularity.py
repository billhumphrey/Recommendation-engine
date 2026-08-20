"""
Popularity-based recommendations.

This is the simplest signal in the system and doubles as the cold-start
fallback: it ranks items purely by a normalized popularity score, optionally
filtered by category. It requires no user history at all.
"""
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.item import Item


def get_popular_items(db: Session, limit: int = 20, category: str | None = None) -> list[tuple[Item, float]]:
    query = db.query(Item)
    if category:
        query = query.filter(Item.category == category)
    items = query.order_by(desc(Item.popularity)).limit(limit).all()

    if not items:
        return []
    max_pop = max(i.popularity for i in items) or 1.0
    return [(item, item.popularity / max_pop) for item in items]

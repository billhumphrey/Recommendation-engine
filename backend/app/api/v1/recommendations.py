from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import User
from app.recommendation.hybrid import get_hybrid_recommendations
from app.schemas.item import ItemOut
from app.schemas.recommendation import RecommendationItem, RecommendationResponse
from app.services import cache
from app.services.auth_dependency import get_current_user

router = APIRouter(prefix="/api/v1/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationResponse)
def get_recommendations(
    limit: int = Query(default=10, le=50),
    category: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cached = cache.get_cached_recommendations(current_user.id) if not category else None
    if cached:
        return RecommendationResponse(
            user_id=current_user.id,
            algorithm_variant="hybrid",
            generated_from_cache=True,
            recommendations=[
                RecommendationItem(item=ItemOut(**r["item"]), score=r["score"], reason=r["reason"])
                for r in cached[:limit]
            ],
        )

    ranked = get_hybrid_recommendations(db, current_user.id, limit=limit, category=category)
    results = [
        RecommendationItem(item=ItemOut.from_orm_item(r.item), score=r.score, reason=r.reason)
        for r in ranked
    ]

    if not category:
        cache.set_cached_recommendations(
            current_user.id,
            [{"item": r.item.model_dump(mode="json"), "score": r.score, "reason": r.reason} for r in results],
        )

    return RecommendationResponse(
        user_id=current_user.id,
        algorithm_variant="hybrid",
        generated_from_cache=False,
        recommendations=results,
    )

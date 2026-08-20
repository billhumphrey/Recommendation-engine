from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.item import Item
from app.models.recommendation import Recommendation
from app.models.user import User as UserModel
from app.models.user_event import UserEvent
from app.schemas.analytics import AnalyticsSummary

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def summary(db: Session = Depends(get_db)):
    total_users = db.query(func.count(UserModel.id)).scalar() or 0
    total_items = db.query(func.count(Item.id)).scalar() or 0
    total_interactions = db.query(func.count(UserEvent.id)).scalar() or 0
    recs_generated = db.query(func.count(Recommendation.id)).scalar() or 0

    def count_type(t):
        return db.query(func.count(UserEvent.id)).filter(UserEvent.event_type == t).scalar() or 0

    clicks = count_type("click")
    likes = count_type("like")
    saves = count_type("save")
    purchases = count_type("purchase")
    views = count_type("view")

    impressions = max(views + clicks, 1)
    ctr = clicks / impressions
    engagement_rate = (clicks + likes + saves) / max(total_interactions, 1)
    conversion_rate = purchases / max(total_interactions, 1)

    return AnalyticsSummary(
        total_users=total_users,
        total_items=total_items,
        total_interactions=total_interactions,
        recommendations_generated=recs_generated,
        clicks=clicks,
        likes=likes,
        saves=saves,
        purchases=purchases,
        ctr=round(ctr, 4),
        engagement_rate=round(engagement_rate, 4),
        conversion_rate=round(conversion_rate, 4),
    )

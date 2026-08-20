from pydantic import BaseModel


class AnalyticsSummary(BaseModel):
    total_users: int
    total_items: int
    total_interactions: int
    recommendations_generated: int
    clicks: int
    likes: int
    saves: int
    purchases: int
    ctr: float
    engagement_rate: float
    conversion_rate: float

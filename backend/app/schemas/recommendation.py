from pydantic import BaseModel

from app.schemas.item import ItemOut


class RecommendationItem(BaseModel):
    item: ItemOut
    score: float
    reason: str


class RecommendationResponse(BaseModel):
    user_id: str
    algorithm_variant: str
    generated_from_cache: bool
    recommendations: list[RecommendationItem]

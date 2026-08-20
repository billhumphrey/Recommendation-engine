from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    description: str
    category: str
    tags: list[str]
    popularity: float
    created_at: datetime

    @classmethod
    def from_orm_item(cls, item):
        return cls(
            id=item.id,
            title=item.title,
            description=item.description,
            category=item.category,
            tags=[t for t in item.tags.split(",") if t],
            popularity=item.popularity,
            created_at=item.created_at,
        )

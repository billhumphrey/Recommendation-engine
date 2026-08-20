from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.item import Item
from app.schemas.item import ItemOut

router = APIRouter(prefix="/api/v1/items", tags=["items"])


@router.get("", response_model=list[ItemOut])
def list_items(
    category: str | None = None,
    search: str | None = None,
    limit: int = Query(default=20, le=100),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(Item)
    if category:
        query = query.filter(Item.category == category)
    if search:
        query = query.filter(Item.title.ilike(f"%{search}%"))
    items = query.order_by(Item.popularity.desc()).offset(offset).limit(limit).all()
    return [ItemOut.from_orm_item(i) for i in items]


@router.get("/{item_id}", response_model=ItemOut)
def get_item(item_id: str, db: Session = Depends(get_db)):
    item = db.query(Item).filter(Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return ItemOut.from_orm_item(item)

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.orm import Session

from app.core.limiter import limiter
from app.database.session import get_db
from app.events.producer import publish_event
from app.models.user import User
from app.models.user_event import UserEvent
from app.schemas.event import EventCreate, EventOut
from app.services.auth_dependency import get_current_user

router = APIRouter(prefix="/api/v1/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=201)
@limiter.limit("120/minute")
def create_event(
    request: Request,
    payload: EventCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event_id = str(uuid.uuid4())
    event = UserEvent(
        id=event_id,
        user_id=current_user.id,
        item_id=payload.item_id,
        event_type=payload.event_type,
    )
    db.add(event)
    db.commit()

    # Cheap DB write happens synchronously; the expensive profile/recommendation
    # update happens asynchronously via the stream + worker (spec section 3/7).
    background_tasks.add_task(publish_event, event_id, current_user.id, payload.item_id, payload.event_type)

    return EventOut(id=event_id, user_id=current_user.id, item_id=payload.item_id, event_type=payload.event_type)

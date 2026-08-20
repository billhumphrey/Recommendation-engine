import uuid

from app.models.user import User
from app.models.user_event import UserEvent
from app.recommendation.hybrid import get_hybrid_recommendations
from app.services.security import hash_password


def test_cold_start_uses_popularity_only(db_session, sample_items, sample_user):
    results = get_hybrid_recommendations(db_session, sample_user.id, limit=10)
    assert len(results) > 0
    # No events yet -> reasons should all be trending/cold-start style, never fabricated personalization
    assert all("Trending now" in r.reason for r in results)
    # Should be ordered by popularity descending
    assert results[0].item.title == "React for Beginners"


def test_hybrid_scores_are_bounded_and_sorted(db_session, sample_items, sample_user):
    python_item = next(i for i in sample_items if i.title == "Intro to Python")
    db_session.add(UserEvent(id=str(uuid.uuid4()), user_id=sample_user.id, item_id=python_item.id, event_type="like"))
    db_session.commit()

    results = get_hybrid_recommendations(db_session, sample_user.id, limit=10)
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 2 for s in scores)  # weighted sum of three [0,1] signals


def test_purchased_items_are_excluded_from_future_recommendations(db_session, sample_items, sample_user):
    python_item = next(i for i in sample_items if i.title == "Intro to Python")
    db_session.add(UserEvent(id=str(uuid.uuid4()), user_id=sample_user.id, item_id=python_item.id, event_type="purchase"))
    db_session.commit()

    results = get_hybrid_recommendations(db_session, sample_user.id, limit=10)
    assert python_item.id not in {r.item.id for r in results}


def test_reasons_are_never_fabricated_for_zero_signal_items(db_session, sample_items):
    """A user who interacted with nothing relevant to a category should get an honest trending reason."""
    user = User(id=str(uuid.uuid4()), email="lonely@example.com", hashed_password=hash_password("x"))
    db_session.add(user)
    db_session.commit()
    results = get_hybrid_recommendations(db_session, user.id, limit=5)
    for r in results:
        assert "Trending now" in r.reason

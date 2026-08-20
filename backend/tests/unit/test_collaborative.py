from app.models.user_event import UserEvent
from app.recommendation import collaborative


def _ev(user_id, item_id, event_type="view"):
    return UserEvent(id=f"{user_id}-{item_id}-{event_type}", user_id=user_id, item_id=item_id, event_type=event_type)


def test_collaborative_scores_items_liked_by_similar_users():
    events = [
        _ev("u1", "item_a", "purchase"),
        _ev("u1", "item_b", "purchase"),
        _ev("u2", "item_a", "purchase"),
        _ev("u2", "item_b", "purchase"),
        _ev("u2", "item_c", "purchase"),
        _ev("u3", "item_d", "purchase"),
    ]
    model = collaborative.build_collaborative_model(events)
    scores = collaborative.score_items_for_user(model, "u1")
    # u1 interacted with a & b; u2 (similar to u1) also interacted with c -> c should score > d
    assert scores.get("item_c", 0) > scores.get("item_d", 0)


def test_collaborative_model_none_for_empty_events():
    model = collaborative.build_collaborative_model([])
    assert model is None
    assert collaborative.score_items_for_user(model, "u1") == {}


def test_collaborative_unknown_user_returns_empty():
    events = [_ev("u1", "item_a")]
    model = collaborative.build_collaborative_model(events)
    assert collaborative.score_items_for_user(model, "unknown_user") == {}

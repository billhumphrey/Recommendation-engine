from app.models.user_event import UserEvent
from app.recommendation import content_based


def test_content_model_scores_similar_items_higher(db_session, sample_items):
    model = content_based.build_content_model(sample_items)
    python_item = next(i for i in sample_items if i.title == "Intro to Python")
    python_apis_item = next(i for i in sample_items if i.title == "Advanced Python APIs")
    react_item = next(i for i in sample_items if i.title == "React for Beginners")

    items_by_id = {i.id: i for i in sample_items}
    fake_event = UserEvent(id="e1", user_id="u1", item_id=python_item.id, event_type="view")

    scores = content_based.score_items_for_user(model, [fake_event], items_by_id)

    # Both python items share vocabulary; python-apis should score higher than react for a python viewer
    assert scores[python_apis_item.id] > scores[react_item.id]


def test_content_model_no_events_returns_empty(db_session, sample_items):
    model = content_based.build_content_model(sample_items)
    scores = content_based.score_items_for_user(model, [], {})
    assert scores == {}

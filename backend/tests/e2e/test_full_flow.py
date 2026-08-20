"""
End-to-end flow required by spec section 19:
Register -> Login -> View item -> Generate event -> Generate recommendations
-> Verify a personalized result.
"""
import uuid

from app.models.item import Item


def test_full_recommendation_flow(api_client, db_session):
    items = [
        Item(id=str(uuid.uuid4()), title="Intro to Machine Learning", description="ml basics for beginners",
             category="Machine Learning", tags="ml,beginner,scikit-learn", popularity=40.0),
        Item(id=str(uuid.uuid4()), title="Advanced ML Pipelines", description="production ml pipelines",
             category="Machine Learning", tags="ml,mlops,advanced", popularity=25.0),
        Item(id=str(uuid.uuid4()), title="Watercolor Painting Basics", description="learn to paint with watercolors",
             category="Art", tags="painting,art,beginner", popularity=10.0),
    ]
    db_session.add_all(items)
    db_session.commit()
    ml_item, ml_advanced_item, art_item = items

    # Register
    r = api_client.post("/api/v1/auth/register", json={"email": "flow@example.com", "password": "pw123456"})
    assert r.status_code == 201

    # Login
    r = api_client.post("/api/v1/auth/login", json={"email": "flow@example.com", "password": "pw123456"})
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # View item (browse endpoint)
    r = api_client.get(f"/api/v1/items/{ml_item.id}", headers=headers)
    assert r.status_code == 200

    # Generate event (like it a few times worth of signal via distinct events)
    for event_type in ["view", "click", "like"]:
        r = api_client.post("/api/v1/events", json={"item_id": ml_item.id, "event_type": event_type}, headers=headers)
        assert r.status_code == 201

    # Generate recommendations
    r = api_client.get("/api/v1/recommendations", headers=headers)
    assert r.status_code == 200
    body = r.json()
    recommended_ids = {rec["item"]["id"] for rec in body["recommendations"]}

    # Verify a personalized result: the other ML item should outrank the unrelated art item
    assert ml_advanced_item.id in recommended_ids
    ml_score = next(rec["score"] for rec in body["recommendations"] if rec["item"]["id"] == ml_advanced_item.id)
    if art_item.id in recommended_ids:
        art_score = next(rec["score"] for rec in body["recommendations"] if rec["item"]["id"] == art_item.id)
        assert ml_score > art_score

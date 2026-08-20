def test_register_login_and_me(api_client, db_session):
    r = api_client.post("/api/v1/auth/register", json={"email": "int1@example.com", "password": "pw123456"})
    assert r.status_code == 201

    r = api_client.post("/api/v1/auth/login", json={"email": "int1@example.com", "password": "pw123456"})
    assert r.status_code == 200
    token = r.json()["access_token"]

    r = api_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "int1@example.com"


def test_duplicate_registration_rejected(api_client):
    api_client.post("/api/v1/auth/register", json={"email": "dup@example.com", "password": "pw123456"})
    r = api_client.post("/api/v1/auth/register", json={"email": "dup@example.com", "password": "pw123456"})
    assert r.status_code == 400


def test_recommendations_require_auth(api_client):
    r = api_client.get("/api/v1/recommendations")
    assert r.status_code == 401


def test_event_creation_requires_valid_event_type(api_client):
    api_client.post("/api/v1/auth/register", json={"email": "ev@example.com", "password": "pw123456"})
    login = api_client.post("/api/v1/auth/login", json={"email": "ev@example.com", "password": "pw123456"})
    token = login.json()["access_token"]

    r = api_client.post(
        "/api/v1/events",
        json={"item_id": "does-not-matter", "event_type": "not_a_real_type"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 422

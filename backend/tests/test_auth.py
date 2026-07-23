def test_signup_then_login_succeeds(client):
    r = client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    assert r.status_code == 201
    assert r.json()["profession_slug"] == "healthcare-doctor"

    r = client.post("/agents/healthcare-doctor/login", json={"username": "arafat", "password": "password123"})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_duplicate_signup_same_agent_rejected(client):
    client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    r = client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    assert r.status_code == 409


def test_wrong_password_rejected(client):
    client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    r = client.post("/agents/healthcare-doctor/login", json={"username": "arafat", "password": "wrong-pass"})
    assert r.status_code == 401


def test_password_is_hashed_not_plaintext(client, db_session):
    from app.models import User

    client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    user = db_session.query(User).filter_by(username="arafat").first()
    assert user.hashed_password != "password123"
    assert user.hashed_password.startswith("$2b$")  # bcrypt hash prefix


def test_same_username_isolated_across_agents(client):
    """
    Core isolation requirement: signing up as 'arafat' under the Doctor
    agent must NOT let that same username/password log into the Lawyer
    agent -- they are entirely separate accounts.
    """
    client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})

    r = client.post("/agents/legal-lawyer/login", json={"username": "arafat", "password": "password123"})
    assert r.status_code == 401


def test_token_from_one_agent_rejected_on_another_agents_chat(client, monkeypatch):
    """
    A test account/token created under one agent must not work under
    another, even though the JWT itself is validly signed and unexpired.
    """
    signup = client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    token = signup.json()["access_token"]

    monkeypatch.setattr("app.routers.chat.generate_reply", lambda system_prompt, messages: "mocked reply")

    r = client.post(
        "/agents/legal-lawyer/chat",
        json={"messages": [{"role": "user", "content": "Hi"}]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 403


def test_token_works_on_its_own_agent_chat(client, monkeypatch):
    signup = client.post("/agents/healthcare-doctor/signup", json={"username": "arafat", "password": "password123"})
    token = signup.json()["access_token"]

    monkeypatch.setattr("app.routers.chat.generate_reply", lambda system_prompt, messages: "mocked reply")

    r = client.post(
        "/agents/healthcare-doctor/chat",
        json={"messages": [{"role": "user", "content": "Hi"}]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 200
    assert r.json()["content"] == "mocked reply"

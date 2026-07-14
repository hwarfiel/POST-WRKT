"""Auth flow tests: age gate, password policy, verification gating, lockout,
and token refresh."""

from tests.conftest import register


def _signup_body(**over):
    body = {
        "email": "a@example.com",
        "username": "alice",
        "password": "Password123",
        "date_of_birth": "1995-01-01",
        "timezone": "UTC",
        "display_name": "Alice",
        "accept_legal": True,
    }
    body.update(over)
    return body


def test_age_gate_blocks_under_17(client):
    resp = client.post("/auth/signup", json=_signup_body(date_of_birth="2015-01-01"))
    assert resp.status_code == 403


def test_legal_acceptance_required(client):
    resp = client.post("/auth/signup", json=_signup_body(accept_legal=False))
    assert resp.status_code == 400


def test_weak_password_rejected(client):
    resp = client.post("/auth/signup", json=_signup_body(password="short"))
    assert resp.status_code == 400


def test_duplicate_email_or_username_conflicts(client):
    assert client.post("/auth/signup", json=_signup_body()).status_code == 201
    dup = client.post("/auth/signup", json=_signup_body(username="alice2"))
    assert dup.status_code == 409


def test_posting_requires_verified_email(client):
    # Register WITHOUT verifying.
    u = register(client, "bob", verify=False)
    resp = client.post(
        "/posts",
        json={"image_key": "k", "thumb_key": "t", "source": "natty", "caption": ""},
        headers=u["headers"],
    )
    assert resp.status_code == 403


def test_login_lockout_after_repeated_failures(client):
    register(client, "carol", verify=False)
    # 5 wrong attempts trip the lockout (MAX_LOGIN_FAILURES default 5).
    for _ in range(5):
        client.post("/auth/login", params={"email": "carol@example.com", "password": "wrong"})
    locked = client.post(
        "/auth/login", params={"email": "carol@example.com", "password": "Password123"}
    )
    assert locked.status_code == 429


def test_token_refresh_issues_new_pair(client):
    resp = client.post("/auth/signup", json=_signup_body())
    refresh = resp.json()["refresh_token"]
    r = client.post("/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_password_reset_does_not_leak_account_existence(client):
    r = client.post("/auth/password-reset/request", json={"email": "nobody@example.com"})
    assert r.status_code == 200  # same response whether or not the email exists

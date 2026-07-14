"""Shared pytest fixtures.

Points the app at an isolated temporary SQLite database *before* any app module
is imported (so the cached engine binds to it), then creates a fresh schema per
test. Provides a TestClient plus small helpers to register/verify users so tests
read declaratively.
"""

from __future__ import annotations

import os
import tempfile

import pytest

# Must run before importing app.* so the engine binds to this DB.
_DB_FD, _DB_PATH = tempfile.mkstemp(suffix=".db")
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_PATH}"
os.environ["SECRET_KEY"] = "test-secret"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_schema():
    """Recreate all tables around each test for full isolation."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def register(client, username: str, verify: bool = True, **overrides) -> dict:
    """Register a user, optionally verifying their email. Returns auth headers +
    the created user's id/username."""
    body = {
        "email": f"{username}@example.com",
        "username": username,
        "password": "Password123",
        "date_of_birth": "1995-01-01",
        "timezone": overrides.get("timezone", "UTC"),
        "display_name": overrides.get("display_name", username),
        "accept_legal": True,
    }
    resp = client.post("/auth/signup", json=body)
    assert resp.status_code == 201, resp.text
    tokens = resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    if verify:
        from app.services.email import ConsoleEmail

        # The verification token was just delivered to the console backend.
        _to, _subj, msg = ConsoleEmail.sent[-1]
        token = msg.rsplit(": ", 1)[-1].strip()
        r = client.post("/auth/verify-email", json={"token": token})
        assert r.status_code == 200, r.text

    return {"headers": headers, "username": username}

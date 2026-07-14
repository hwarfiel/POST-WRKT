"""RBAC/admin surface, audit logging, and account-deletion completeness."""

from sqlalchemy import select

from app.database import SessionLocal
from app.models import AuditLog, Comment, Post, Reaction, User, UserRole
from tests.conftest import register


def _promote(username: str, role: UserRole) -> None:
    with SessionLocal() as db:
        u = db.execute(select(User).where(User.username == username)).scalar_one()
        u.role = role
        db.commit()


def _post(client, headers, image_key="ok.jpg"):
    return client.post(
        "/posts",
        json={"image_key": image_key, "thumb_key": "t.jpg", "source": "natty", "caption": ""},
        headers=headers,
    )


def test_non_staff_cannot_access_moderation_queue(client):
    u = register(client, "regular")
    assert client.get("/admin/moderation/queue", headers=u["headers"]).status_code == 403


def test_moderator_can_remove_post_and_action_is_audited(client):
    mod = register(client, "mod")
    _promote("mod", UserRole.moderator)
    poster = register(client, "poster")
    pid = _post(client, poster["headers"]).json()["id"]

    r = client.delete(f"/admin/posts/{pid}", headers=mod["headers"])
    assert r.status_code == 200

    with SessionLocal() as db:
        post = db.get(Post, pid)
        assert post.is_deleted is True
        logs = db.execute(select(AuditLog).where(AuditLog.action == "remove_post")).all()
        assert len(logs) == 1


def test_moderator_cannot_ban_only_super_admin_can(client):
    mod = register(client, "mod")
    _promote("mod", UserRole.moderator)
    register(client, "victim")
    vp = client.get("/users/victim", headers=mod["headers"]).json()
    assert client.post(f"/admin/users/{vp['id']}/ban", headers=mod["headers"]).status_code == 403


def test_super_admin_can_ban(client):
    admin = register(client, "admin")
    _promote("admin", UserRole.super_admin)
    victim = register(client, "victim")
    vp = client.get("/users/victim", headers=admin["headers"]).json()
    assert client.post(f"/admin/users/{vp['id']}/ban", headers=admin["headers"]).status_code == 200

    # Banned user is rejected on authenticated requests.
    assert client.get("/me", headers=victim["headers"]).status_code == 403


def test_analytics_returns_kpis(client):
    admin = register(client, "admin")
    _promote("admin", UserRole.super_admin)
    _post(client, admin["headers"])
    data = client.get("/admin/analytics", headers=admin["headers"]).json()
    assert data["total_users"] >= 1
    assert "natty_ratio" in data


def test_account_deletion_requires_confirmation(client):
    u = register(client, "leaver")
    bad = client.request("DELETE", "/me", params={"confirm": "nope"}, headers=u["headers"])
    assert bad.status_code == 400


def test_account_deletion_removes_all_user_data(client):
    u = register(client, "leaver")
    friend = register(client, "friend")
    # Create content owned by the leaver + a reaction/comment they made.
    pid = _post(client, u["headers"]).json()["id"]
    fpid = _post(client, friend["headers"]).json()["id"]
    client.post(f"/posts/{fpid}/muscle", headers=u["headers"])
    client.post(f"/posts/{fpid}/comments", json={"body": "nice"}, headers=u["headers"])

    with SessionLocal() as db:
        uid = db.execute(select(User).where(User.username == "leaver")).scalar_one().id

    r = client.request("DELETE", "/me", params={"confirm": "DELETE"}, headers=u["headers"])
    assert r.status_code == 200

    with SessionLocal() as db:
        assert db.execute(select(Post).where(Post.id == pid)).scalar_one_or_none() is None
        assert db.execute(select(Reaction).where(Reaction.user_id == uid)).first() is None
        assert db.execute(select(Comment).where(Comment.user_id == uid)).first() is None
        user = db.get(User, uid)
        assert user.is_deleted is True
        assert user.email == f"deleted-{uid}@deleted.invalid"
        assert user.password_hash == ""

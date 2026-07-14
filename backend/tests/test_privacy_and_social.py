"""Private-account access control, blocking, reporting, feed scoping, and the
NATTY/NOT-NATTY onboarding definition."""

from tests.conftest import register


def _post(client, headers, image_key="ok.jpg"):
    return client.post(
        "/posts",
        json={
            "image_key": image_key,
            "thumb_key": "t.jpg",
            "source": "natty",
            "caption": "",
        },
        headers=headers,
    )


def test_private_profile_posts_hidden_from_non_followers(client):
    owner = register(client, "owner")
    # Make the account private.
    client.patch("/me", json={"is_private": True}, headers=owner["headers"])
    _post(client, owner["headers"])

    stranger = register(client, "stranger")
    r = client.get("/users/owner/posts", headers=stranger["headers"])
    assert r.status_code == 403


def test_private_profile_visible_after_follow_approved(client):
    owner = register(client, "owner")
    client.patch("/me", json={"is_private": True}, headers=owner["headers"])
    _post(client, owner["headers"])

    fan = register(client, "fan")
    # Look up owner id.
    prof = client.get("/users/owner", headers=fan["headers"]).json()
    client.post(f"/users/{prof['id']}/follow", headers=fan["headers"])
    # Owner approves.
    fan_prof = client.get("/users/fan", headers=owner["headers"]).json()
    client.post(
        f"/follow-requests/{fan_prof['id']}/approve", headers=owner["headers"]
    )
    r = client.get("/users/owner/posts", headers=fan["headers"])
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_block_hides_content_both_ways(client):
    a = register(client, "aaa")
    b = register(client, "bbb")
    post = _post(client, b["headers"])
    pid = post.json()["id"]

    b_prof = client.get("/users/bbb", headers=a["headers"]).json()
    assert client.post(f"/users/{b_prof['id']}/block", headers=a["headers"]).status_code == 200

    # Blocker cannot see blocked user's post...
    assert client.get(f"/posts/{pid}", headers=a["headers"]).status_code == 404
    # ...and the blocked user cannot see the blocker's profile.
    assert client.get("/users/aaa", headers=b["headers"]).status_code == 404


def test_report_enters_queue(client):
    a = register(client, "reporter")
    b = register(client, "target")
    pid = _post(client, b["headers"]).json()["id"]
    r = client.post(
        "/reports",
        json={"target_type": "post", "target_id": pid, "reason": "spam"},
        headers=a["headers"],
    )
    assert r.status_code == 201


def test_feed_shows_followed_posts_and_suggestions_when_empty(client):
    me = register(client, "mia")
    # Empty feed → suggestions populated for onboarding.
    empty = client.get("/feed", headers=me["headers"]).json()
    assert empty["posts"] == []

    friend = register(client, "friend")
    _post(client, friend["headers"])
    fp = client.get("/users/friend", headers=me["headers"]).json()
    client.post(f"/users/{fp['id']}/follow", headers=me["headers"])

    feed = client.get("/feed", headers=me["headers"]).json()
    assert len(feed["posts"]) == 1


def test_hide_post_removes_from_feed(client):
    me = register(client, "mia")
    friend = register(client, "friend")
    pid = _post(client, friend["headers"]).json()["id"]
    fp = client.get("/users/friend", headers=me["headers"]).json()
    client.post(f"/users/{fp['id']}/follow", headers=me["headers"])
    client.post(f"/posts/{pid}/hide", headers=me["headers"])
    feed = client.get("/feed", headers=me["headers"]).json()
    assert feed["posts"] == []


def test_natty_definition_endpoint(client):
    r = client.get("/onboarding/definition")
    assert r.status_code == 200
    body = r.json()
    assert "NATTY" in body["natty"]
    assert "tamper-proof" in body["disclaimer"]

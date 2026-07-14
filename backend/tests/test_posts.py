"""Post lifecycle tests: one-per-day enforcement, moderation gating (a flagged
image must never go public), delete-does-not-free-slot, and caption edit."""

from tests.conftest import register


def _post(client, headers, source="natty", image_key="ok.jpg", caption=""):
    return client.post(
        "/posts",
        json={
            "image_key": image_key,
            "thumb_key": image_key.replace(".jpg", "_t.jpg"),
            "source": source,
            "caption": caption,
        },
        headers=headers,
    )


def test_clean_image_is_approved_and_public(client):
    u = register(client, "alice")
    r = _post(client, u["headers"])
    assert r.status_code == 201
    assert r.json()["moderation_status"] == "approved"


def test_flagged_image_is_rejected_and_not_public(client):
    u = register(client, "bob")
    # Stub moderation blocks keys containing a blocking label.
    r = _post(client, u["headers"], image_key="csam.jpg")
    assert r.status_code == 201
    assert r.json()["moderation_status"] == "rejected"

    # A second viewer must not be able to see the rejected post.
    viewer = register(client, "viewer")
    pid = r.json()["id"]
    seen = client.get(f"/posts/{pid}", headers=viewer["headers"])
    assert seen.status_code == 404


def test_one_post_per_day_enforced(client):
    u = register(client, "carol")
    assert _post(client, u["headers"]).status_code == 201
    second = _post(client, u["headers"], image_key="again.jpg")
    assert second.status_code == 409


def test_delete_does_not_free_daily_slot(client):
    u = register(client, "dave")
    first = _post(client, u["headers"])
    pid = first.json()["id"]
    assert client.delete(f"/posts/{pid}", headers=u["headers"]).status_code == 200
    # Still blocked from posting again the same local day.
    assert _post(client, u["headers"], image_key="two.jpg").status_code == 409


def test_caption_is_editable(client):
    u = register(client, "erin")
    pid = _post(client, u["headers"], caption="first").json()["id"]
    r = client.patch(f"/posts/{pid}", json={"caption": "edited"}, headers=u["headers"])
    assert r.status_code == 200
    assert r.json()["caption"] == "edited"


def test_natty_vs_not_natty_source_recorded(client):
    u = register(client, "frank")
    r = _post(client, u["headers"], source="not_natty")
    assert r.json()["source"] == "not_natty"

"""Today's feed = approved posts from accounts you follow.

Scope is deliberately limited to followed accounts (global/nearby discovery lives
in Discover) so the feed query stays cheap as the graph grows. Hidden posts and
blocked users are filtered out. Brand-new users follow nobody, so the endpoint
returns suggested accounts to follow instead of an empty list.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import (
    Block,
    Follow,
    FollowStatus,
    HiddenPost,
    ModerationStatus,
    Post,
    User,
)
from app.queries import now_utc, serialize_post
from app.services.streaks import to_local_date

router = APIRouter(tags=["feed"])


@router.get("/feed")
def get_feed(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict:
    """Return today's posts from followed users, newest first.

    Response shape: ``{"posts": [...], "suggestions": [...]}``. ``suggestions`` is
    populated (public accounts you don't yet follow) only when the feed is empty,
    so the client can render an onboarding state instead of a blank screen.
    """
    today = to_local_date(now_utc(), user.timezone)

    followed = select(Follow.followee_id).where(
        Follow.follower_id == user.id, Follow.status == FollowStatus.accepted
    )
    hidden = select(HiddenPost.post_id).where(HiddenPost.user_id == user.id)
    blocked = select(Block.blocked_id).where(Block.blocker_id == user.id)
    blocked_by = select(Block.blocker_id).where(Block.blocked_id == user.id)

    stmt = (
        select(Post)
        .where(
            Post.user_id.in_(followed),
            Post.local_date == today,
            Post.is_deleted.is_(False),
            Post.moderation_status == ModerationStatus.approved,
            Post.id.notin_(hidden),
            Post.user_id.notin_(blocked),
            Post.user_id.notin_(blocked_by),
        )
        .order_by(Post.created_at.desc())
    )
    posts = db.execute(stmt).scalars().all()

    suggestions: list[dict] = []
    if not posts:
        suggestions = _suggested_accounts(db, user)

    return {
        "posts": [serialize_post(db, p, user).model_dump() for p in posts],
        "suggestions": suggestions,
    }


def _suggested_accounts(db: Session, user: User, limit: int = 10) -> list[dict]:
    """Public, non-blocked accounts the user doesn't follow, most-active first."""
    followed = select(Follow.followee_id).where(Follow.follower_id == user.id)
    blocked = select(Block.blocked_id).where(Block.blocker_id == user.id)
    blocked_by = select(Block.blocker_id).where(Block.blocked_id == user.id)

    rows = db.execute(
        select(User, func.count(Post.id).label("posts"))
        .outerjoin(Post, (Post.user_id == User.id) & (Post.is_deleted.is_(False)))
        .where(
            User.id != user.id,
            User.is_private.is_(False),
            User.is_deleted.is_(False),
            User.is_banned.is_(False),
            User.id.notin_(followed),
            User.id.notin_(blocked),
            User.id.notin_(blocked_by),
        )
        .group_by(User.id)
        .order_by(func.count(Post.id).desc())
        .limit(limit)
    ).all()
    return [
        {"id": u.id, "username": u.username, "display_name": u.display_name}
        for u, _posts in rows
    ]


@router.post("/posts/{post_id}/hide", response_model=None)
def hide_post(
    post_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """Remove a single post from your feed (idempotent)."""
    exists = db.execute(
        select(HiddenPost).where(
            HiddenPost.user_id == user.id, HiddenPost.post_id == post_id
        )
    ).scalar_one_or_none()
    if not exists:
        db.add(HiddenPost(user_id=user.id, post_id=post_id))
        db.commit()
    return {"detail": "Post hidden"}

"""Reusable query and serialization helpers shared across routers.

Keeps blocking checks, counting, and ``PostOut``/``ProfileOut`` assembly in one
place so every endpoint applies the same visibility and safety rules.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    Block,
    Comment,
    Follow,
    FollowStatus,
    Post,
    Reaction,
    User,
)
from app.schemas import PostOut, ProfileOut
from app.services.storage import get_storage

_storage = get_storage()


def is_blocked_between(db: Session, a_id: int, b_id: int) -> bool:
    """True if either user has blocked the other (blocking is symmetric in effect)."""
    stmt = select(Block.id).where(
        or_(
            (Block.blocker_id == a_id) & (Block.blocked_id == b_id),
            (Block.blocker_id == b_id) & (Block.blocked_id == a_id),
        )
    )
    return db.execute(stmt).first() is not None


def is_following(db: Session, follower_id: int, followee_id: int) -> bool:
    """True if an accepted follow edge exists."""
    stmt = select(Follow.id).where(
        Follow.follower_id == follower_id,
        Follow.followee_id == followee_id,
        Follow.status == FollowStatus.accepted,
    )
    return db.execute(stmt).first() is not None


def can_view_profile(db: Session, viewer: User, target: User) -> bool:
    """Enforce private-account access control.

    A private profile's posts are visible only to the owner, accepted followers,
    and staff. Blocked pairs never see each other.
    """
    if viewer.id == target.id or viewer.is_staff:
        return True
    if is_blocked_between(db, viewer.id, target.id):
        return False
    if not target.is_private:
        return True
    return is_following(db, viewer.id, target.id)


def post_counts(db: Session, post_id: int) -> tuple[int, int]:
    """Return ``(muscle_count, comment_count)`` for a post."""
    muscles = db.scalar(select(func.count(Reaction.id)).where(Reaction.post_id == post_id))
    comments = db.scalar(select(func.count(Comment.id)).where(Comment.post_id == post_id))
    return int(muscles or 0), int(comments or 0)


def days_worked_out(db: Session, user_id: int) -> int:
    """Total non-deleted posts — shown on the profile as 'Days Worked Out'."""
    return int(
        db.scalar(
            select(func.count(Post.id)).where(
                Post.user_id == user_id, Post.is_deleted.is_(False)
            )
        )
        or 0
    )


def user_local_post_dates(db: Session, user_id: int) -> list:
    """Local post dates for a user, used by streak computation."""
    rows = db.execute(
        select(Post.local_date).where(
            Post.user_id == user_id, Post.is_deleted.is_(False)
        )
    ).all()
    return [r[0] for r in rows]


def serialize_post(db: Session, post: Post, viewer: User) -> PostOut:
    """Build the API representation of a post for ``viewer``."""
    author = db.get(User, post.user_id)
    muscles, comments = post_counts(db, post.id)
    muscled = (
        db.execute(
            select(Reaction.id).where(
                Reaction.post_id == post.id, Reaction.user_id == viewer.id
            )
        ).first()
        is not None
    )
    return PostOut(
        id=post.id,
        user_id=post.user_id,
        username=author.username if author else "",
        image_url=_storage.public_url(post.image_key),
        thumb_url=_storage.public_url(post.thumb_key),
        caption=post.caption,
        source=post.source if isinstance(post.source, str) else post.source.value,
        moderation_status=(
            post.moderation_status
            if isinstance(post.moderation_status, str)
            else post.moderation_status.value
        ),
        created_at=post.created_at,
        muscle_count=muscles,
        comment_count=comments,
        muscled_by_me=muscled,
    )


def serialize_profile(db: Session, user: User, streak: int) -> ProfileOut:
    """Build the API representation of a profile."""
    return ProfileOut(
        id=user.id,
        username=user.username,
        display_name=user.display_name,
        bio=user.bio,
        avatar_url=_storage.public_url(user.avatar_key) if user.avatar_key else None,
        is_private=user.is_private,
        workout_schedule=user.workout_schedule,
        days_worked_out=days_worked_out(db, user.id),
        streak=streak,
    )


def now_utc() -> datetime:
    return datetime.now(UTC)

"""Profiles: view (with privacy control), edit, view a user's posts, and the
permanent account deletion flow.

'Days Worked Out' = total posts; 'Streak' = consecutive local days posted,
computed by the pure functions in ``services.streaks``. Account deletion actually
removes the user's content and personal data (GDPR/CCPA), not just a flag flip.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import (
    Block,
    Comment,
    EmailToken,
    Follow,
    HiddenPost,
    ModerationStatus,
    Notification,
    Post,
    Reaction,
    Report,
    User,
)
from app.queries import (
    can_view_profile,
    now_utc,
    serialize_post,
    serialize_profile,
    user_local_post_dates,
)
from app.schemas import MessageOut, PostOut, ProfileOut, ProfileUpdate
from app.services.streaks import compute_streak, to_local_date

router = APIRouter(tags=["profiles"])


def _streak_for(db: Session, user: User) -> int:
    dates = user_local_post_dates(db, user.id)
    today = to_local_date(now_utc(), user.timezone)
    return compute_streak(dates, today)


@router.get("/me", response_model=ProfileOut)
def get_me(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ProfileOut:
    return serialize_profile(db, user, _streak_for(db, user))


@router.patch("/me", response_model=ProfileOut)
def update_me(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProfileOut:
    """Update editable profile fields (partial)."""
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return serialize_profile(db, user, _streak_for(db, user))


@router.get("/users/{username}", response_model=ProfileOut)
def get_profile(
    username: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProfileOut:
    target = db.execute(
        select(User).where(User.username == username, User.is_deleted.is_(False))
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    # Blocked users can't see each other at all.
    from app.queries import is_blocked_between

    if is_blocked_between(db, user.id, target.id) and not user.is_staff:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return serialize_profile(db, target, _streak_for(db, target))


@router.get("/users/{username}/posts", response_model=list[PostOut])
def get_user_posts(
    username: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(30, le=100),
) -> list[PostOut]:
    """A user's approved posts, respecting private-account access control."""
    target = db.execute(
        select(User).where(User.username == username, User.is_deleted.is_(False))
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if not can_view_profile(db, user, target):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is private")

    # Owner/staff see all their posts; others see only approved ones.
    conditions = [Post.user_id == target.id, Post.is_deleted.is_(False)]
    if user.id != target.id and not user.is_staff:
        conditions.append(Post.moderation_status == ModerationStatus.approved)

    posts = db.execute(
        select(Post).where(*conditions).order_by(Post.created_at.desc()).limit(limit)
    ).scalars().all()
    return [serialize_post(db, p, user) for p in posts]


@router.delete("/me", response_model=MessageOut)
def delete_account(
    confirm: str = Query(description="Must equal the string 'DELETE' to proceed"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageOut:
    """Permanently delete the account and its data.

    Requires an explicit ``confirm=DELETE`` (the client shows a double
    confirmation with 'permanent and cannot be undone' messaging). Removes posts,
    social edges, reactions, comments, notifications, reports filed, and tokens,
    then anonymizes and marks the user deleted so the row can't be reused or
    re-identified.
    """
    if confirm != "DELETE":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Deletion must be explicitly confirmed"
        )
    uid = user.id
    # Remove the user's content and personal data across the schema.
    db.execute(delete(Reaction).where(Reaction.user_id == uid))
    db.execute(delete(Comment).where(Comment.user_id == uid))
    db.execute(delete(HiddenPost).where(HiddenPost.user_id == uid))
    db.execute(delete(Notification).where(Notification.user_id == uid))
    db.execute(delete(EmailToken).where(EmailToken.user_id == uid))
    db.execute(
        delete(Follow).where(
            (Follow.follower_id == uid) | (Follow.followee_id == uid)
        )
    )
    db.execute(
        delete(Block).where((Block.blocker_id == uid) | (Block.blocked_id == uid))
    )
    db.execute(delete(Report).where(Report.reporter_id == uid))
    db.execute(delete(Post).where(Post.user_id == uid))

    # Anonymize the residual account row and tombstone it.
    user.email = f"deleted-{uid}@deleted.invalid"
    user.username = f"deleted_{uid}"
    user.password_hash = ""
    user.display_name = ""
    user.bio = ""
    user.avatar_key = None
    user.city = None
    user.geohash = None
    user.workout_schedule = None
    user.is_deleted = True
    db.commit()
    return MessageOut(detail="Account permanently deleted")

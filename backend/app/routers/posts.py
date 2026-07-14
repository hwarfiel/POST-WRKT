"""Posting: pre-signed upload, one-per-day creation with moderation gating,
caption edit, delete, muscle reactions, and comments.

Publish timing: a new post starts ``pending`` and is immediately visible to its
author. The moderation scan runs synchronously here; only an approving scan flips
it to ``approved`` (public). A rejected scan stays non-public and, for CSAM,
triggers the NCMEC reporting pathway. Deleting a post does NOT free the daily
slot (prevents gaming), because ``local_date`` rows are checked including
soft-deleted posts for the daily gate.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_verified
from app.models import (
    Comment,
    ModerationStatus,
    Notification,
    Post,
    PostSource,
    Reaction,
    User,
)
from app.models.safety import NotificationType
from app.queries import (
    can_view_profile,
    is_blocked_between,
    now_utc,
    serialize_post,
)
from app.schemas import (
    CaptionUpdate,
    CommentCreate,
    CommentOut,
    MessageOut,
    PostCreate,
    PostOut,
)
from app.services.moderation import get_moderation, report_to_ncmec
from app.services.storage import get_storage
from app.services.streaks import to_local_date

router = APIRouter(tags=["posts"])
_storage = get_storage()
_moderation = get_moderation()


@router.post("/uploads/presign")
def presign_upload(
    content_type: str = "image/jpeg", user: User = Depends(require_verified)
):
    """Return pre-signed PUT URLs + object keys for the full and thumb images.

    The client compresses/resizes, PUTs bytes directly to storage, then calls
    ``POST /posts`` with the returned keys."""
    image_key = _storage.new_key(user.id, "full")
    thumb_key = _storage.new_key(user.id, "thumb")
    return {
        "image": {"key": image_key, "url": _storage.presign_put(image_key, content_type)},
        "thumb": {"key": thumb_key, "url": _storage.presign_put(thumb_key, content_type)},
    }


@router.post("/posts", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_verified),
) -> PostOut:
    """Create today's post (one per local day) and run moderation gating."""
    today = to_local_date(now_utc(), user.timezone)

    # One post per day in the user's local timezone. Deleted posts still count
    # for the day so deleting can't unlock a second slot.
    already = db.execute(
        select(Post.id).where(Post.user_id == user.id, Post.local_date == today)
    ).first()
    if already:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "You have already posted today"
        )

    # Strip EXIF/GPS before retaining the image.
    _storage.strip_exif(payload.image_key)

    post = Post(
        user_id=user.id,
        image_key=payload.image_key,
        thumb_key=payload.thumb_key,
        caption=payload.caption,
        source=PostSource(payload.source),
        local_date=today,
        moderation_status=ModerationStatus.pending,
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    # Moderation gate: only an approving scan makes the post public.
    decision = _moderation.scan(post.image_key)
    post.moderation_labels = ",".join(decision.labels) or None
    post.moderation_status = (
        ModerationStatus.approved if decision.approved else ModerationStatus.rejected
    )
    if decision.requires_ncmec_report:
        report_to_ncmec(post.image_key, user.id)
    db.commit()
    db.refresh(post)

    return serialize_post(db, post, user)


def _load_visible_post(db: Session, post_id: int, viewer: User) -> Post:
    post = db.get(Post, post_id)
    if post is None or post.is_deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    author = db.get(User, post.user_id)
    if is_blocked_between(db, viewer.id, author.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    # Non-public posts are visible only to the author and staff.
    if not post.is_public and viewer.id != post.user_id and not viewer.is_staff:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    if not can_view_profile(db, viewer, author):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    return post


@router.get("/posts/{post_id}", response_model=PostOut)
def get_post(
    post_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PostOut:
    post = _load_visible_post(db, post_id, user)
    return serialize_post(db, post, user)


@router.patch("/posts/{post_id}", response_model=PostOut)
def edit_caption(
    post_id: int,
    payload: CaptionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PostOut:
    """Only the caption is editable after posting."""
    post = db.get(Post, post_id)
    if post is None or post.is_deleted or post.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    post.caption = payload.caption
    db.commit()
    db.refresh(post)
    return serialize_post(db, post, user)


@router.delete("/posts/{post_id}", response_model=MessageOut)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageOut:
    """Soft-delete your post. Does NOT grant a second post that day."""
    post = db.get(Post, post_id)
    if post is None or post.is_deleted or post.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    post.is_deleted = True
    db.commit()
    return MessageOut(detail="Post deleted (daily slot remains used)")


# --- Reactions (Muscle) --------------------------------------------------------
@router.post("/posts/{post_id}/muscle", response_model=MessageOut)
def muscle(
    post_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageOut:
    """Toggle the Muscle reaction on a post; notifies the author on add."""
    post = _load_visible_post(db, post_id, user)
    existing = db.execute(
        select(Reaction).where(Reaction.post_id == post_id, Reaction.user_id == user.id)
    ).scalar_one_or_none()
    if existing:
        db.delete(existing)
        db.commit()
        return MessageOut(detail="Muscle removed")

    db.add(Reaction(post_id=post_id, user_id=user.id))
    if post.user_id != user.id:
        db.add(
            Notification(
                user_id=post.user_id,
                type=NotificationType.muscle,
                actor_id=user.id,
                post_id=post_id,
            )
        )
    db.commit()
    return MessageOut(detail="Muscled")


# --- Comments ------------------------------------------------------------------
@router.post("/posts/{post_id}/comments", response_model=CommentOut)
def add_comment(
    post_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CommentOut:
    post = _load_visible_post(db, post_id, user)
    comment = Comment(post_id=post_id, user_id=user.id, body=payload.body)
    db.add(comment)
    if post.user_id != user.id:
        db.add(
            Notification(
                user_id=post.user_id,
                type=NotificationType.comment,
                actor_id=user.id,
                post_id=post_id,
            )
        )
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id,
        user_id=user.id,
        username=user.username,
        body=comment.body,
        created_at=comment.created_at,
    )


@router.get("/posts/{post_id}/comments", response_model=list[CommentOut])
def list_comments(
    post_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[CommentOut]:
    _load_visible_post(db, post_id, user)
    rows = db.execute(
        select(Comment, User)
        .join(User, User.id == Comment.user_id)
        .where(Comment.post_id == post_id)
        .order_by(Comment.created_at.asc())
    ).all()
    return [
        CommentOut(
            id=c.id,
            user_id=c.user_id,
            username=u.username,
            body=c.body,
            created_at=c.created_at,
        )
        for c, u in rows
    ]

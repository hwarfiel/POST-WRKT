"""Follow graph, follow-request approval, blocking, and reporting.

Blocking is a required, first-class action (Apple rejects UGC apps without it):
it removes any follow edges both directions and prevents future interaction.
Following a private account creates a ``pending`` request the target must
approve. Reports feed the moderation queue.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Block, Follow, FollowStatus, Notification, Report, User
from app.models.safety import NotificationType, ReportTargetType
from app.queries import is_blocked_between
from app.schemas import MessageOut, ReportCreate

router = APIRouter(tags=["social"])


def _get_target(db: Session, user_id: int) -> User:
    target = db.get(User, user_id)
    if target is None or target.is_deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return target


@router.post("/users/{user_id}/follow", response_model=MessageOut)
def follow(
    user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> MessageOut:
    """Follow a user, or send a request if their account is private."""
    if user_id == user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot follow yourself")
    target = _get_target(db, user_id)
    if is_blocked_between(db, user.id, user_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Unavailable")

    existing = db.execute(
        select(Follow).where(
            Follow.follower_id == user.id, Follow.followee_id == user_id
        )
    ).scalar_one_or_none()
    if existing:
        return MessageOut(detail=f"Already {existing.status.value}")

    status_ = FollowStatus.pending if target.is_private else FollowStatus.accepted
    db.add(Follow(follower_id=user.id, followee_id=user_id, status=status_))
    db.add(
        Notification(
            user_id=user_id,
            type=(
                NotificationType.follow_request
                if target.is_private
                else NotificationType.follow
            ),
            actor_id=user.id,
        )
    )
    db.commit()
    return MessageOut(
        detail="Follow request sent" if target.is_private else "Now following"
    )


@router.delete("/users/{user_id}/follow", response_model=MessageOut)
def unfollow(
    user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> MessageOut:
    db.execute(
        delete(Follow).where(
            Follow.follower_id == user.id, Follow.followee_id == user_id
        )
    )
    db.commit()
    return MessageOut(detail="Unfollowed")


@router.post("/follow-requests/{follower_id}/approve", response_model=MessageOut)
def approve_request(
    follower_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageOut:
    """Approve a pending follow request for your (private) account."""
    req = db.execute(
        select(Follow).where(
            Follow.follower_id == follower_id,
            Follow.followee_id == user.id,
            Follow.status == FollowStatus.pending,
        )
    ).scalar_one_or_none()
    if req is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No pending request")
    req.status = FollowStatus.accepted
    db.add(
        Notification(
            user_id=follower_id,
            type=NotificationType.follow_accepted,
            actor_id=user.id,
        )
    )
    db.commit()
    return MessageOut(detail="Request approved")


@router.post("/users/{user_id}/block", response_model=MessageOut)
def block(
    user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> MessageOut:
    """Block a user: removes follow edges both ways and prevents interaction."""
    if user_id == user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot block yourself")
    _get_target(db, user_id)

    if not db.execute(
        select(Block).where(Block.blocker_id == user.id, Block.blocked_id == user_id)
    ).scalar_one_or_none():
        db.add(Block(blocker_id=user.id, blocked_id=user_id))

    # Sever any follow relationship in either direction.
    db.execute(
        delete(Follow).where(
            or_(
                (Follow.follower_id == user.id) & (Follow.followee_id == user_id),
                (Follow.follower_id == user_id) & (Follow.followee_id == user.id),
            )
        )
    )
    db.commit()
    return MessageOut(detail="User blocked")


@router.delete("/users/{user_id}/block", response_model=MessageOut)
def unblock(
    user_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> MessageOut:
    db.execute(
        delete(Block).where(Block.blocker_id == user.id, Block.blocked_id == user_id)
    )
    db.commit()
    return MessageOut(detail="User unblocked")


@router.post("/reports", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def report(
    payload: ReportCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageOut:
    """File a report against a post or profile; enters the moderation queue."""
    db.add(
        Report(
            reporter_id=user.id,
            target_type=ReportTargetType(payload.target_type),
            target_id=payload.target_id,
            reason=payload.reason,
        )
    )
    db.commit()
    return MessageOut(detail="Report submitted. Our team reviews reports within 24h.")

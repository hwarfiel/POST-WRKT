"""In-app notification center mirroring pushes, plus mark-as-read.

Notifications are written by the actions that generate them (muscle, comment,
follow, follow request/accept). This router exposes them and read-state; the push
delivery (Expo → APNs/FCM) is a thin adapter that would fan out the same rows.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Notification, User
from app.schemas import MessageOut, NotificationOut

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(50, le=100),
) -> list[NotificationOut]:
    rows = db.execute(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
    ).scalars().all()
    return [
        NotificationOut(
            id=n.id,
            type=n.type if isinstance(n.type, str) else n.type.value,
            actor_id=n.actor_id,
            post_id=n.post_id,
            is_read=n.is_read,
            created_at=n.created_at,
        )
        for n in rows
    ]


@router.post("/read-all", response_model=MessageOut)
def mark_all_read(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> MessageOut:
    db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    db.commit()
    return MessageOut(detail="All notifications marked read")

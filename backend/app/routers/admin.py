"""Admin & moderation surface (RBAC-gated).

* Moderators+: review the moderation queue (reported + auto-flagged posts),
  remove posts, resolve reports, and view any profile.
* Super admins only: ban/unban accounts and change roles.

Every state-changing admin action writes an :class:`AuditLog` row (who did what,
to what, when) for accountability and dispute resolution. The analytics endpoint
returns the product KPIs from the spec.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_staff, require_super_admin
from app.models import (
    AuditLog,
    Follow,
    ModerationStatus,
    Post,
    PostSource,
    Report,
    User,
    UserRole,
)
from app.models.safety import ReportStatus
from app.schemas import MessageOut

router = APIRouter(prefix="/admin", tags=["admin"])


def _audit(
    db: Session, admin: User, action: str, target_type: str, target_id: int, detail=None
) -> None:
    db.add(
        AuditLog(
            admin_id=admin.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )
    )


@router.get("/moderation/queue")
def moderation_queue(
    db: Session = Depends(get_db),
    admin: User = Depends(require_staff),
    limit: int = Query(50, le=200),
) -> dict:
    """Auto-flagged (rejected) posts and open reports awaiting human review."""
    flagged = db.execute(
        select(Post)
        .where(
            Post.moderation_status == ModerationStatus.rejected,
            Post.is_deleted.is_(False),
        )
        .order_by(Post.created_at.desc())
        .limit(limit)
    ).scalars().all()
    reports = db.execute(
        select(Report)
        .where(Report.status == ReportStatus.open)
        .order_by(Report.created_at.desc())
        .limit(limit)
    ).scalars().all()
    return {
        "flagged_posts": [
            {
                "id": p.id,
                "user_id": p.user_id,
                "labels": p.moderation_labels,
                "created_at": p.created_at.isoformat(),
            }
            for p in flagged
        ],
        "open_reports": [
            {
                "id": r.id,
                "target_type": r.target_type
                if isinstance(r.target_type, str)
                else r.target_type.value,
                "target_id": r.target_id,
                "reason": r.reason,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ],
    }


@router.delete("/posts/{post_id}", response_model=MessageOut)
def admin_remove_post(
    post_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_staff),
) -> MessageOut:
    """Remove any post (moderation). Recorded in the audit log."""
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    post.is_deleted = True
    post.moderation_status = ModerationStatus.removed
    _audit(db, admin, "remove_post", "post", post_id)
    db.commit()
    return MessageOut(detail="Post removed")


@router.post("/reports/{report_id}/resolve", response_model=MessageOut)
def resolve_report(
    report_id: int,
    dismiss: bool = Query(False, description="Dismiss instead of actioning"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_staff),
) -> MessageOut:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    report.status = ReportStatus.dismissed if dismiss else ReportStatus.resolved
    report.resolved_at = datetime.now(UTC)
    _audit(db, admin, "resolve_report", "report", report_id, "dismissed" if dismiss else None)
    db.commit()
    return MessageOut(detail="Report resolved")


@router.post("/posts/{post_id}/appeal-approve", response_model=MessageOut)
def approve_appeal(
    post_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_staff),
) -> MessageOut:
    """Appeals path: reinstate a wrongly-flagged post."""
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    post.moderation_status = ModerationStatus.approved
    post.is_deleted = False
    _audit(db, admin, "approve_appeal", "post", post_id)
    db.commit()
    return MessageOut(detail="Post reinstated")


@router.post("/users/{user_id}/ban", response_model=MessageOut)
def ban_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> MessageOut:
    """Ban an account from the platform (super admin only)."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    target.is_banned = True
    _audit(db, admin, "ban_user", "user", user_id)
    db.commit()
    return MessageOut(detail="User banned")


@router.post("/users/{user_id}/unban", response_model=MessageOut)
def unban_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> MessageOut:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    target.is_banned = False
    _audit(db, admin, "unban_user", "user", user_id)
    db.commit()
    return MessageOut(detail="User unbanned")


@router.post("/users/{user_id}/role", response_model=MessageOut)
def set_role(
    user_id: int,
    role: str = Query(pattern="^(user|moderator|super_admin)$"),
    db: Session = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> MessageOut:
    """Assign a platform role (super admin only)."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    target.role = UserRole(role)
    _audit(db, admin, "set_role", "user", user_id, role)
    db.commit()
    return MessageOut(detail=f"Role set to {role}")


@router.get("/audit-log")
def audit_log(
    db: Session = Depends(get_db),
    admin: User = Depends(require_staff),
    limit: int = Query(100, le=500),
) -> list[dict]:
    rows = db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    ).scalars().all()
    return [
        {
            "id": r.id,
            "admin_id": r.admin_id,
            "action": r.action,
            "target_type": r.target_type,
            "target_id": r.target_id,
            "detail": r.detail,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/analytics")
def analytics(
    db: Session = Depends(get_db), admin: User = Depends(require_staff)
) -> dict:
    """Product KPIs: signups, active bans, posts today, NATTY ratio, reports, etc."""
    now = datetime.now(UTC)
    day_ago = now - timedelta(days=1)
    month_ago = now - timedelta(days=30)

    def count(stmt) -> int:
        return int(db.scalar(stmt) or 0)

    total_users = count(select(func.count(User.id)).where(User.is_deleted.is_(False)))
    new_signups_24h = count(
        select(func.count(User.id)).where(User.created_at >= day_ago)
    )
    active_bans = count(select(func.count(User.id)).where(User.is_banned.is_(True)))
    posts_24h = count(
        select(func.count(Post.id)).where(
            Post.created_at >= day_ago, Post.is_deleted.is_(False)
        )
    )
    natty = count(
        select(func.count(Post.id)).where(
            Post.source == PostSource.natty, Post.is_deleted.is_(False)
        )
    )
    total_posts = count(select(func.count(Post.id)).where(Post.is_deleted.is_(False)))
    open_reports = count(
        select(func.count(Report.id)).where(Report.status == ReportStatus.open)
    )
    follows = count(select(func.count(Follow.id)))

    return {
        "total_users": total_users,
        "new_signups_24h": new_signups_24h,
        "mau_est": count(
            select(func.count(User.id)).where(User.created_at >= month_ago)
        ),
        "active_bans": active_bans,
        "posts_last_24h": posts_24h,
        "natty_ratio": round(natty / total_posts, 3) if total_posts else 0.0,
        "open_reports": open_reports,
        "follow_edges": follows,
    }

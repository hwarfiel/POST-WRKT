"""Discover: nearby public posts, typo-tolerant user search, suggested friends,
and opt-in coarse location.

Location is fuzzed to a city-level geohash prefix (never exact coordinates).
Search uses a similarity ratio locally; production uses Postgres ``pg_trgm`` (or
Typesense/Algolia) for scale and speed. Everything here is restricted to public,
non-blocked accounts and approved posts.
"""

from __future__ import annotations

from difflib import SequenceMatcher

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Block, ModerationStatus, Post, User
from app.queries import now_utc, serialize_post
from app.schemas import LocationUpdate, MessageOut, PostOut
from app.services.geo import encode_geohash, neighbors_prefix
from app.services.streaks import to_local_date

router = APIRouter(prefix="/discover", tags=["discover"])


def _blocked_ids(db: Session, uid: int) -> set[int]:
    out = db.execute(
        select(Block.blocked_id).where(Block.blocker_id == uid)
    ).scalars().all()
    by = db.execute(
        select(Block.blocker_id).where(Block.blocked_id == uid)
    ).scalars().all()
    return set(out) | set(by)


@router.put("/location", response_model=MessageOut)
def set_location(
    payload: LocationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> MessageOut:
    """Store an opt-in, coarsened location (geohash + city). Raw lat/lng is
    reduced immediately and never persisted."""
    user.geohash = encode_geohash(payload.lat, payload.lng)
    user.city = payload.city
    db.commit()
    return MessageOut(detail="Location updated (stored at city level only)")


@router.get("/nearby", response_model=list[PostOut])
def nearby(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(30, le=100),
) -> list[PostOut]:
    """Today's approved posts from public accounts in the same coarse area."""
    if not user.geohash:
        return []
    prefix = neighbors_prefix(user.geohash)
    today = to_local_date(now_utc(), user.timezone)
    blocked = _blocked_ids(db, user.id)

    rows = db.execute(
        select(Post)
        .join(User, User.id == Post.user_id)
        .where(
            User.is_private.is_(False),
            User.is_deleted.is_(False),
            User.is_banned.is_(False),
            User.geohash.like(f"{prefix}%"),
            User.id != user.id,
            Post.local_date == today,
            Post.is_deleted.is_(False),
            Post.moderation_status == ModerationStatus.approved,
        )
        .order_by(Post.created_at.desc())
        .limit(limit)
    ).scalars().all()
    return [serialize_post(db, p, user) for p in rows if p.user_id not in blocked]


@router.get("/search")
def search_users(
    q: str = Query(min_length=1, max_length=30),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(20, le=50),
) -> list[dict]:
    """Typo-tolerant username/display-name search over public, non-blocked users."""
    blocked = _blocked_ids(db, user.id)
    candidates = db.execute(
        select(User).where(
            User.is_deleted.is_(False),
            User.is_banned.is_(False),
            User.id != user.id,
        )
    ).scalars().all()

    ql = q.lower()

    def score(u: User) -> float:
        best = 0.0
        for field in (u.username, u.display_name or ""):
            fl = field.lower()
            if ql in fl:  # substring match ranks highly
                best = max(best, 0.9 + 0.1 * (len(ql) / max(len(fl), 1)))
            best = max(best, SequenceMatcher(None, ql, fl).ratio())
        return best

    scored = [
        (score(u), u)
        for u in candidates
        if u.id not in blocked and not (u.is_private and u.id != user.id)
    ]
    scored = [pair for pair in scored if pair[0] >= 0.4]
    scored.sort(key=lambda p: p[0], reverse=True)
    return [
        {"id": u.id, "username": u.username, "display_name": u.display_name}
        for _s, u in scored[:limit]
    ]


@router.get("/suggested")
def suggested_friends(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    limit: int = Query(10, le=50),
) -> list[dict]:
    """Suggest nearby public users (falls back to any public users if no location)."""
    blocked = _blocked_ids(db, user.id)
    conditions = [
        User.is_private.is_(False),
        User.is_deleted.is_(False),
        User.is_banned.is_(False),
        User.id != user.id,
    ]
    if user.geohash:
        conditions.append(User.geohash.like(f"{neighbors_prefix(user.geohash)}%"))
    rows = db.execute(select(User).where(*conditions).limit(limit * 2)).scalars().all()
    return [
        {"id": u.id, "username": u.username, "display_name": u.display_name}
        for u in rows
        if u.id not in blocked
    ][:limit]

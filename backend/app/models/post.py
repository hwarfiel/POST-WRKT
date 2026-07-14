"""Daily post model.

Each post references image object keys (the bytes live in object storage/CDN,
never in Postgres). ``source`` records whether the photo was shot live in-app
(NATTY) or uploaded (NOT-NATTY). ``local_date`` is the poster's local calendar
date at capture time and is what "one post per day" and streaks key off of, so it
is stored explicitly rather than recomputed. ``moderation_status`` gates public
visibility — a flagged photo must never become public.
"""

from __future__ import annotations

import enum
from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PostSource(str, enum.Enum):
    natty = "natty"  # captured live in-app (green tag)
    not_natty = "not_natty"  # uploaded from library (red tag)


class ModerationStatus(str, enum.Enum):
    pending = "pending"  # scan not yet complete; visible only to the poster
    approved = "approved"  # scan passed; public
    rejected = "rejected"  # scan/human flagged; never public
    removed = "removed"  # taken down by an admin after the fact


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    image_key: Mapped[str] = mapped_column(String(255))
    thumb_key: Mapped[str] = mapped_column(String(255))
    caption: Mapped[str] = mapped_column(String(500), default="")

    source: Mapped[PostSource] = mapped_column(String(16))
    moderation_status: Mapped[ModerationStatus] = mapped_column(
        String(16), default=ModerationStatus.pending, index=True
    )
    moderation_labels: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Poster's local calendar date — the unit for daily/streak logic.
    local_date: Mapped[date] = mapped_column(Date, index=True)

    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    @property
    def is_public(self) -> bool:
        """Visible to non-authors only once approved and not removed/deleted."""
        return (
            not self.is_deleted
            and self.moderation_status == ModerationStatus.approved
        )

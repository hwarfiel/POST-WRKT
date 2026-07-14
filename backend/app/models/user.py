"""User account model.

Holds identity, auth state, profile fields, timezone (critical: all "day" logic
runs in the user's local zone), privacy flag, and platform-moderation flags
(ban). Role is a first-class enum column used for RBAC — never a spoofable
free-text "user type".
"""

from __future__ import annotations

import enum
from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UserRole(str, enum.Enum):
    """Platform roles. Ordinary users have ``user``; staff are elevated."""

    user = "user"
    moderator = "moderator"
    super_admin = "super_admin"


def _utcnow() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Identity / auth
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(String(20), default=UserRole.user)

    # Profile
    display_name: Mapped[str] = mapped_column(String(50), default="")
    bio: Mapped[str] = mapped_column(String(280), default="")
    avatar_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    workout_schedule: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Compliance / policy
    date_of_birth: Mapped[date] = mapped_column(Date)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_private: Mapped[bool] = mapped_column(Boolean, default=False)
    accepted_legal_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Location (fuzzed to city level only — never exact coordinates)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    geohash: Mapped[str | None] = mapped_column(String(12), index=True, nullable=True)

    # Moderation / lifecycle
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    @property
    def is_staff(self) -> bool:
        """True for moderator/super_admin — used by RBAC dependencies."""
        return self.role in (UserRole.moderator, UserRole.super_admin)

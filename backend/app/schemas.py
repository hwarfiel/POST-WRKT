"""Pydantic request/response schemas (API contract).

Grouped by feature. Response models deliberately omit sensitive fields
(password hash, exact location) so serialization can't leak them.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---------------------------------------------------------------------
class SignupRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: str
    date_of_birth: date
    timezone: str = "UTC"
    display_name: str = ""
    accept_legal: bool = Field(description="EULA + Privacy + Terms acceptance")


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class VerifyRequest(BaseModel):
    token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str


# --- Users / profiles ---------------------------------------------------------
class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=50)
    bio: str | None = Field(default=None, max_length=280)
    workout_schedule: str | None = Field(default=None, max_length=500)
    is_private: bool | None = None
    timezone: str | None = None


class ProfileOut(BaseModel):
    id: int
    username: str
    display_name: str
    bio: str
    avatar_url: str | None
    is_private: bool
    workout_schedule: str | None
    days_worked_out: int  # total posts
    streak: int


# --- Posts / feed -------------------------------------------------------------
class PostCreate(BaseModel):
    image_key: str
    thumb_key: str
    source: str = Field(pattern="^(natty|not_natty)$")
    caption: str = Field(default="", max_length=500)


class CaptionUpdate(BaseModel):
    caption: str = Field(max_length=500)


class PostOut(BaseModel):
    id: int
    user_id: int
    username: str
    image_url: str
    thumb_url: str
    caption: str
    source: str  # natty | not_natty (drives the green/red tag)
    moderation_status: str
    created_at: datetime
    muscle_count: int
    comment_count: int
    muscled_by_me: bool


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=500)


class CommentOut(BaseModel):
    id: int
    user_id: int
    username: str
    body: str
    created_at: datetime


# --- Discover / safety --------------------------------------------------------
class LocationUpdate(BaseModel):
    lat: float
    lng: float
    city: str | None = None


class ReportCreate(BaseModel):
    target_type: str = Field(pattern="^(post|profile)$")
    target_id: int
    reason: str = Field(default="", max_length=280)


class NotificationOut(BaseModel):
    id: int
    type: str
    actor_id: int | None
    post_id: int | None
    is_read: bool
    created_at: datetime


class MessageOut(BaseModel):
    detail: str

"""Authentication: signup, login (with lockout), token refresh, email
verification, and password reset.

Security properties implemented here:

* Age gate (>= ``MIN_AGE``) at signup, legal acceptance required.
* Password policy enforced; passwords stored only as PBKDF2 hashes.
* Repeated failed logins increment a counter and temporarily lock the account.
* Verification/reset use single-use, expiring tokens delivered via email.
* Password-reset responses don't reveal whether an email exists.
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import EmailToken, User
from app.schemas import (
    MessageOut,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    SignupRequest,
    TokenPair,
    VerifyRequest,
)
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    password_policy_error,
    verify_password,
)
from app.services.email import send_password_reset, send_verification

router = APIRouter(prefix="/auth", tags=["auth"])
_settings = get_settings()


def _age_years(dob, on: datetime) -> int:
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


def _issue_email_token(db: Session, user_id: int, purpose: str, hours: int = 24) -> str:
    token = secrets.token_urlsafe(32)
    db.add(
        EmailToken(
            user_id=user_id,
            token=token,
            purpose=purpose,
            expires_at=datetime.now(UTC) + timedelta(hours=hours),
        )
    )
    db.commit()
    return token


@router.post("/signup", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> TokenPair:
    """Create an account. Enforces age gate, legal acceptance, password policy,
    and unique email/username. Sends a verification email; posting is blocked
    until the email is verified."""
    if not payload.accept_legal:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Must accept EULA/Terms/Privacy")

    if _age_years(payload.date_of_birth, datetime.now(UTC)) < _settings.min_age:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, f"You must be at least {_settings.min_age}"
        )

    if err := password_policy_error(payload.password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, err)

    exists = db.execute(
        select(User).where(
            (User.email == payload.email) | (User.username == payload.username)
        )
    ).scalar_one_or_none()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email or username already in use")

    user = User(
        email=payload.email,
        username=payload.username,
        password_hash=hash_password(payload.password),
        date_of_birth=payload.date_of_birth,
        timezone=payload.timezone,
        display_name=payload.display_name or payload.username,
        accepted_legal_at=datetime.now(UTC),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = _issue_email_token(db, user.id, "verify")
    send_verification(user.email, token)

    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/login", response_model=TokenPair)
def login(
    email: str, password: str, db: Session = Depends(get_db)
) -> TokenPair:
    """Exchange email + password for tokens.

    Uses a per-account failure counter and temporary lockout to blunt brute
    force. Passed as query/form params to match OAuth2 tooling expectations.
    """
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None or user.is_deleted:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    now = datetime.now(UTC)
    if user.locked_until and user.locked_until.replace(tzinfo=UTC) > now:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Account temporarily locked"
        )

    if not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= _settings.max_login_failures:
            user.locked_until = now + timedelta(minutes=_settings.login_lockout_minutes)
            user.failed_login_count = 0
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    # Success resets the failure state.
    user.failed_login_count = 0
    user.locked_until = None
    db.commit()

    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenPair:
    """Exchange a valid refresh token for a fresh access/refresh pair."""
    try:
        claims = decode_token(payload.refresh_token, expected_type="refresh")
        user_id = int(claims["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token") from None

    user = db.get(User, user_id)
    if user is None or user.is_deleted or user.is_banned:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")

    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


def _consume_token(db: Session, token: str, purpose: str) -> EmailToken:
    row = db.execute(
        select(EmailToken).where(EmailToken.token == token, EmailToken.purpose == purpose)
    ).scalar_one_or_none()
    if row is None or row.used_at is not None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or used token")
    if row.expires_at.replace(tzinfo=UTC) < datetime.now(UTC):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Token expired")
    row.used_at = datetime.now(UTC)
    return row


@router.post("/verify-email", response_model=MessageOut)
def verify_email(payload: VerifyRequest, db: Session = Depends(get_db)) -> MessageOut:
    """Mark the account's email as verified using a one-time token."""
    row = _consume_token(db, payload.token, "verify")
    user = db.get(User, row.user_id)
    user.is_verified = True
    db.commit()
    return MessageOut(detail="Email verified")


@router.post("/password-reset/request", response_model=MessageOut)
def request_password_reset(
    payload: PasswordResetRequest, db: Session = Depends(get_db)
) -> MessageOut:
    """Begin a password reset. Always returns success to avoid leaking whether
    an email is registered."""
    user = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()
    if user and not user.is_deleted:
        token = _issue_email_token(db, user.id, "reset", hours=2)
        send_password_reset(user.email, token)
    return MessageOut(detail="If that email exists, a reset link has been sent")


@router.post("/password-reset/confirm", response_model=MessageOut)
def confirm_password_reset(
    payload: PasswordResetConfirm, db: Session = Depends(get_db)
) -> MessageOut:
    """Set a new password given a valid reset token."""
    if err := password_policy_error(payload.new_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, err)
    row = _consume_token(db, payload.token, "reset")
    user = db.get(User, row.user_id)
    user.password_hash = hash_password(payload.new_password)
    user.failed_login_count = 0
    user.locked_until = None
    db.commit()
    return MessageOut(detail="Password updated")

"""Shared FastAPI dependencies: authentication and role-based access control.

``get_current_user`` decodes the Bearer access token and loads the user, refusing
banned/deleted accounts. ``require_verified`` additionally gates actions that need
a verified email (e.g. posting). ``require_staff`` / ``require_super_admin``
enforce RBAC for the admin surface based on the user's ``role`` column.
"""

from __future__ import annotations

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole
from app.security import decode_token

# tokenUrl is where clients exchange credentials; used by OpenAPI/Swagger.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """Resolve the authenticated user from an access token, or 401."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise credentials_error from None

    user = db.get(User, user_id)
    if user is None or user.is_deleted:
        raise credentials_error
    if user.is_banned:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is banned")
    return user


def require_verified(user: User = Depends(get_current_user)) -> User:
    """Require a verified email — enforced before a user's first post."""
    if not user.is_verified:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Email verification required before posting"
        )
    return user


def require_staff(user: User = Depends(get_current_user)) -> User:
    """Allow moderators and super admins only."""
    if not user.is_staff:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Staff access required")
    return user


def require_super_admin(user: User = Depends(get_current_user)) -> User:
    """Allow super admins only (e.g. banning, role changes)."""
    if user.role != UserRole.super_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Super admin access required")
    return user

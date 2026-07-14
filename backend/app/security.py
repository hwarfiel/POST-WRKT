"""Password hashing and JWT access/refresh token helpers.

Passwords are hashed with PBKDF2-HMAC-SHA256 (stdlib ``hashlib``) using a random
per-password salt, so the backend has no native crypto build dependency and runs
identically on every platform. Tokens are signed with the app ``secret_key``
(HS256). ``access`` tokens are short-lived; ``refresh`` tokens are long-lived and
stored by the client in device secure storage (Keychain/Keystore).
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

import jwt

from app.config import get_settings

_settings = get_settings()

# PBKDF2 parameters. Iteration count is a security/perf tradeoff; safe to raise.
_PBKDF2_ITERATIONS = 200_000
_ALGO = "HS256"


# --- Passwords -----------------------------------------------------------------


def hash_password(password: str) -> str:
    """Return ``pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>``."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Constant-time verification of ``password`` against a stored hash."""
    try:
        _scheme, iterations, salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), hash_hex)


# --- Password policy -----------------------------------------------------------


def password_policy_error(password: str) -> str | None:
    """Return a human-readable reason the password is unacceptable, or ``None``.

    Rules: at least 8 characters, containing a letter and a digit. Kept simple
    and explicit so it can be surfaced verbatim to the client.
    """
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if not any(c.isalpha() for c in password):
        return "Password must contain a letter."
    if not any(c.isdigit() for c in password):
        return "Password must contain a number."
    return None


# --- Tokens --------------------------------------------------------------------


def _create_token(subject: str, token_type: str, expires: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires).timestamp()),
    }
    return jwt.encode(payload, _settings.secret_key, algorithm=_ALGO)


def create_access_token(user_id: int | str) -> str:
    """Short-lived token sent as ``Authorization: Bearer`` on every request."""
    return _create_token(
        str(user_id), "access", timedelta(minutes=_settings.access_token_ttl_minutes)
    )


def create_refresh_token(user_id: int | str) -> str:
    """Long-lived token the client exchanges for a fresh access token."""
    return _create_token(
        str(user_id), "refresh", timedelta(days=_settings.refresh_token_ttl_days)
    )


def decode_token(token: str, expected_type: str | None = None) -> dict:
    """Decode/verify a token, raising ``jwt`` errors on failure.

    ``expected_type`` guards against using a refresh token where an access token
    is required (and vice versa).
    """
    payload = jwt.decode(token, _settings.secret_key, algorithms=[_ALGO])
    if expected_type and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Expected {expected_type} token")
    return payload

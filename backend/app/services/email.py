"""Transactional email abstraction (verification + password reset).

The ``console`` backend logs the message (dev/test) so flows are exercisable with
no provider. Production swaps in SES/Resend/Postmark. Tokens themselves are
created and validated in the auth router; this module only delivers them.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from app.config import get_settings

_settings = get_settings()
_log = logging.getLogger("postwrkt.email")


class EmailBackend(ABC):
    @abstractmethod
    def send(self, to: str, subject: str, body: str) -> None: ...


class ConsoleEmail(EmailBackend):
    """Dev backend that logs emails instead of sending them."""

    # Records every send so tests can assert on delivered content.
    sent: list[tuple[str, str, str]] = []

    def send(self, to: str, subject: str, body: str) -> None:
        ConsoleEmail.sent.append((to, subject, body))
        _log.info("EMAIL to=%s subject=%s\n%s", to, subject, body)


def get_email() -> EmailBackend:
    # Only the console backend is implemented in this build; prod adds others.
    return ConsoleEmail()


def send_verification(to: str, token: str) -> None:
    get_email().send(
        to,
        "Verify your POST-WRKT email",
        f"Welcome to POST-WRKT! Verify your email with token: {token}",
    )


def send_password_reset(to: str, token: str) -> None:
    get_email().send(
        to,
        "Reset your POST-WRKT password",
        f"Use this token to reset your password: {token}",
    )

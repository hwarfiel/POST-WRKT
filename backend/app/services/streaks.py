"""Streak and "local day" logic — the single most bug-prone part of the app.

All rules operate on the *user's local calendar date*, computed by converting a
UTC timestamp into the user's IANA timezone. These functions are pure (no DB, no
clock access except the ``now`` you pass in) precisely so they can be unit-tested
exhaustively across timezones and midnight boundaries.

Definitions
-----------
* **Local day of a post**: the calendar date of the post's UTC ``created_at``
  once converted to the user's timezone.
* **Current streak**: the number of consecutive local days, ending at the most
  recent posted day, on which the user posted — *but only if that run is still
  "alive"*. A run is alive when the most recent posted day is today or yesterday
  (local). Missing a full local day breaks the streak to 0.

Example: user posts Mon, Tue, Wed then nothing.
  * Queried Wed or Thu → streak 3 (alive: last post is today/yesterday).
  * Queried Fri → streak 0 (Thursday was missed).
"""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo


def to_local_date(when_utc: datetime, tz: str) -> date:
    """Convert a UTC datetime to the user's local calendar date.

    ``when_utc`` may be naive (assumed UTC) or tz-aware. ``tz`` is an IANA name
    such as ``"America/New_York"``; an unknown name falls back to UTC.
    """
    try:
        zone = ZoneInfo(tz)
    except Exception:
        zone = ZoneInfo("UTC")
    if when_utc.tzinfo is None:
        when_utc = when_utc.replace(tzinfo=ZoneInfo("UTC"))
    return when_utc.astimezone(zone).date()


def local_today(now_utc: datetime, tz: str) -> date:
    """The user's current local date given the current UTC instant."""
    return to_local_date(now_utc, tz)


def compute_streak(post_dates: list[date], today: date) -> int:
    """Return the current streak given the set of local days with a post.

    ``post_dates`` are local calendar dates (order/duplicates don't matter);
    ``today`` is the user's local "today". See module docstring for the rule.
    """
    if not post_dates:
        return 0

    posted = set(post_dates)
    last = max(posted)

    # Alive only if the most recent posted day is today or yesterday.
    days_since_last = (today - last).days
    if days_since_last > 1:
        return 0

    # Count consecutive days walking backwards from the last posted day.
    streak = 0
    cursor = last
    while cursor in posted:
        streak += 1
        cursor = date.fromordinal(cursor.toordinal() - 1)
    return streak


def has_posted_today(post_dates: list[date], today: date) -> bool:
    """Whether the user already has a post on their local ``today``.

    This is the one-post-per-day gate; enforcing on ``local_date`` means the
    slot resets at the user's local midnight, not UTC midnight.
    """
    return today in set(post_dates)

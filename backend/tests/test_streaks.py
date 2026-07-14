"""Unit tests for streak / local-day logic — the highest-risk feature.

Covers timezone conversion at UTC-midnight boundaries, consecutive-day counting,
the 'alive today or yesterday' grace rule, and the break-to-zero case.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.services.streaks import (
    compute_streak,
    has_posted_today,
    local_today,
    to_local_date,
)


def test_utc_instant_maps_to_previous_day_in_western_tz():
    # 02:00 UTC is still the previous evening in New York (UTC-5 in January).
    when = datetime(2026, 1, 2, 2, 0, tzinfo=ZoneInfo("UTC"))
    assert to_local_date(when, "America/New_York") == date(2026, 1, 1)


def test_utc_instant_maps_to_next_day_in_eastern_tz():
    # 22:00 UTC is already the next morning in Tokyo (UTC+9).
    when = datetime(2026, 1, 1, 22, 0, tzinfo=ZoneInfo("UTC"))
    assert to_local_date(when, "Asia/Tokyo") == date(2026, 1, 2)


def test_unknown_timezone_falls_back_to_utc():
    when = datetime(2026, 1, 1, 12, 0, tzinfo=ZoneInfo("UTC"))
    assert to_local_date(when, "Not/AZone") == date(2026, 1, 1)


def test_naive_datetime_treated_as_utc():
    assert to_local_date(datetime(2026, 1, 1, 12, 0), "UTC") == date(2026, 1, 1)


def test_streak_counts_consecutive_days():
    days = [date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)]
    assert compute_streak(days, today=date(2026, 1, 3)) == 3


def test_streak_alive_when_last_post_was_yesterday():
    # Missed nothing yet: queried the day after the last post → still counts.
    days = [date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)]
    assert compute_streak(days, today=date(2026, 1, 4)) == 3


def test_streak_breaks_after_a_full_missed_day():
    days = [date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)]
    # Two days later with no post on the 4th → broken.
    assert compute_streak(days, today=date(2026, 1, 5)) == 0


def test_streak_ignores_gap_before_current_run():
    days = [date(2026, 1, 1), date(2026, 1, 5), date(2026, 1, 6)]
    assert compute_streak(days, today=date(2026, 1, 6)) == 2


def test_streak_handles_duplicates_and_unordered_input():
    days = [date(2026, 1, 3), date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)]
    assert compute_streak(days, today=date(2026, 1, 3)) == 3


def test_empty_history_is_zero():
    assert compute_streak([], today=date(2026, 1, 1)) == 0


def test_streak_across_month_boundary():
    days = [date(2026, 1, 30), date(2026, 1, 31), date(2026, 2, 1)]
    assert compute_streak(days, today=date(2026, 2, 1)) == 3


def test_has_posted_today():
    days = [date(2026, 1, 1)]
    assert has_posted_today(days, date(2026, 1, 1)) is True
    assert has_posted_today(days, date(2026, 1, 2)) is False


def test_local_today_matches_zone():
    when = datetime(2026, 1, 1, 2, 0, tzinfo=ZoneInfo("UTC"))
    assert local_today(when, "America/New_York") == date(2025, 12, 31)

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from app.modules.ai.hours import (
    DAYS,
    TimeRange,
    away_is_due,
    away_message,
    is_active,
    next_start,
    shown_time,
)

DUBAI = ZoneInfo("Asia/Dubai")
EVERY_DAY = [TimeRange(days=list(DAYS), start="09:00", end="18:00")]
NIGHT = [TimeRange(days=list(DAYS), start="22:00", end="06:00")]
WEEKDAYS = [TimeRange(days=["mon", "tue", "wed", "thu", "fri"], start="09:00", end="18:00")]


def on(day: int, clock: str) -> datetime:
    """December 2026: the 21st is a Monday, the 26th a Saturday."""
    return datetime.fromisoformat(f"2026-12-{day} {clock}").replace(tzinfo=DUBAI)


@pytest.mark.parametrize(
    ("clock", "active"),
    [("08:59", False), ("09:00", True), ("17:59", True), ("18:00", False), ("02:00", False)],
)
def test_inside(clock: str, active: bool) -> None:
    assert is_active(EVERY_DAY, on(21, clock), DUBAI) is active


@pytest.mark.parametrize(
    ("clock", "active"), [("23:30", True), ("05:00", True), ("07:00", False), ("21:59", False)]
)
def test_overnight(clock: str, active: bool) -> None:
    assert is_active(NIGHT, on(21, clock), DUBAI) is active


def test_overnight_belongs_to_the_day_it_starts() -> None:
    friday = [TimeRange(days=["fri"], start="22:00", end="06:00")]
    assert is_active(friday, on(26, "05:00"), DUBAI)
    assert not is_active(friday, on(25, "05:00"), DUBAI)


def test_same_start_and_end_is_a_whole_day() -> None:
    monday = [TimeRange(days=["mon"], start="00:00", end="00:00")]
    assert is_active(monday, on(21, "00:00"), DUBAI)
    assert is_active(monday, on(21, "23:59"), DUBAI)
    assert not is_active(monday, on(22, "00:00"), DUBAI)


def test_timezone_change_applies_at_once() -> None:
    at = on(21, "09:30")
    assert is_active(EVERY_DAY, at, DUBAI)
    assert not is_active(EVERY_DAY, at, ZoneInfo("Europe/London"))  # 05:30 there


def test_next_start() -> None:
    assert next_start(EVERY_DAY, on(21, "02:00"), DUBAI) == on(21, "09:00")
    assert next_start(EVERY_DAY, on(21, "09:00"), DUBAI) == on(22, "09:00")
    assert next_start(WEEKDAYS, on(25, "20:00"), DUBAI) == on(28, "09:00")
    once = [TimeRange(days=["mon"], start="09:00", end="10:00")]
    assert next_start(once, on(21, "11:00"), DUBAI) == on(28, "09:00")
    assert next_start([], on(21, "09:00"), DUBAI) is None


def test_next_period() -> None:
    """Silent after one away message, until the AI was active again."""
    sent = on(21, "02:00")
    assert away_is_due(EVERY_DAY, None, sent, DUBAI)
    assert not away_is_due(EVERY_DAY, sent, on(21, "02:10"), DUBAI)
    assert not away_is_due(EVERY_DAY, sent, on(21, "08:59"), DUBAI)
    assert away_is_due(EVERY_DAY, sent, on(21, "19:00"), DUBAI)


def test_away_message() -> None:
    now, starts = on(21, "02:00"), on(21, "09:00")
    text = "I can reply again at {time}."
    said = away_message(text, True, starts, now)
    assert said == "Hi! I'm the AI assistant. I can reply again at 9:00."


def test_doesnt_say_ai() -> None:
    now, starts = on(21, "02:00"), on(21, "09:00")
    assert away_message("Back at {time}.", False, starts, now) == "Hi! Back at 9:00."


def test_shown_time() -> None:
    assert shown_time(on(21, "21:30"), on(21, "02:00")) == "21:30"
    assert shown_time(on(28, "09:00"), on(25, "20:00")) == "9:00 on Monday"


@pytest.mark.parametrize(
    "wrong",
    [{"days": []}, {"start": "9:00"}, {"end": "24:00"}, {"days": ["monday"]}],
    ids=str,
)
def test_wrong_range(wrong: dict) -> None:
    with pytest.raises(ValidationError):
        TimeRange(**{"days": ["mon"], "start": "09:00", "end": "18:00"} | wrong)


def test_days_in_order_and_once() -> None:
    one = TimeRange(days=["sun", "mon", "sun"], start="09:00", end="18:00")
    assert one.days == ["mon", "sun"]

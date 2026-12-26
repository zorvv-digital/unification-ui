"""When the AI is active. All times are wall-clock times in the timezone of the business."""

import re
from collections.abc import Iterator, Sequence
from datetime import datetime, time, timedelta
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

Day = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAYS: tuple[Day, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ClockTime = Annotated[str, StringConstraints(pattern=re.compile(r"^([01]\d|2[0-3]):[0-5]\d$"))]


def _in_order(days: list[Day]) -> list[Day]:
    return [day for day in DAYS if day in days]


class TimeRange(BaseModel):
    days: Annotated[list[Day], Field(min_length=1), AfterValidator(_in_order)]
    """The days on which it starts."""
    start: ClockTime
    end: ClockTime
    """Not later than `start` = on the next day."""


def _periods(
    ranges: Sequence[TimeRange], first: int, last: int, around: datetime
) -> Iterator[tuple[datetime, datetime]]:
    """Every start and end from `first` to `last` days after `around`."""
    for offset in range(first, last + 1):
        day = around.date() + timedelta(days=offset)
        for one in ranges:
            if DAYS[day.weekday()] in one.days:
                start = datetime.combine(day, time.fromisoformat(one.start))
                end = datetime.combine(day, time.fromisoformat(one.end))
                yield start, end if end > start else end + timedelta(days=1)


def _local(at: datetime, zone: ZoneInfo) -> datetime:
    return at.astimezone(zone).replace(tzinfo=None)


def is_active(ranges: Sequence[TimeRange], at: datetime, zone: ZoneInfo) -> bool:
    now = _local(at, zone)
    return any(start <= now < end for start, end in _periods(ranges, -1, 0, now))


def next_start(ranges: Sequence[TimeRange], after: datetime, zone: ZoneInfo) -> datetime | None:
    """The first start later than `after`; `None` without any range."""
    now = _local(after, zone)
    starts = [start for start, _ in _periods(ranges, 0, 7, now) if start > now]
    return min(starts).replace(tzinfo=zone) if starts else None


def shown_time(at: datetime, now: datetime) -> str:
    """ "9:00", and with the day when that is more than a day away."""
    text = f"{at.hour}:{at:%M}"
    return text if at - now <= timedelta(days=1) else f"{text} on {at:%A}"


def away_is_due(
    ranges: Sequence[TimeRange], sent_at: datetime | None, now: datetime, zone: ZoneInfo
) -> bool:
    """Once, then silence until the AI was active again."""
    if sent_at is None:
        return True
    since = next_start(ranges, sent_at, zone)
    return since is not None and since <= now


def away_message(text: str, says_ai: bool, starts: datetime | None, now: datetime) -> str:
    hello = "Hi! I'm the AI assistant." if says_ai else "Hi!"
    time = shown_time(starts, now) if starts else ""
    return f"{hello} {text.replace('{time}', time)}"

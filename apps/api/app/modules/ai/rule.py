"""May the AI reply, and when? Only facts in, a decision out: the reply rule of the design."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal

GateReason = Literal[
    "business_blocked",
    "channel_disconnected",
    "agent_not_ready",
    "account_off",
    "platform_off",
    "chat_off",
]
StopReason = Literal[
    GateReason,
    "superseded",
    "human_replied",
    "outside_active_hours",
    "window_closed",
    "voice_not_supported",
]


@dataclass(frozen=True)
class Gates:
    """All must be open. In the order in which a reason is shown."""

    not_blocked: bool
    connected: bool
    agent_ready: bool
    account_on: bool
    platform_on: bool
    chat_on: bool

    def closed(self) -> GateReason | None:
        reasons: list[tuple[bool, GateReason]] = [
            (self.not_blocked, "business_blocked"),
            (self.connected, "channel_disconnected"),
            (self.agent_ready, "agent_not_ready"),
            (self.account_on, "account_off"),
            (self.platform_on, "platform_off"),
            (self.chat_on, "chat_off"),
        ]
        return next((reason for is_open, reason in reasons if not is_open), None)


def reply_at(
    written_at: datetime,
    delay: timedelta,
    human_first: timedelta,
    person_active_at: datetime | None,
    person_wait: timedelta,
) -> datetime:
    """Step 2: the latest of the three."""
    times = [written_at + delay, written_at + human_first]
    if person_active_at:
        times.append(person_active_at + person_wait)
    return max(times)


@dataclass(frozen=True)
class Moment:
    """What is true about one customer message right now."""

    now: datetime
    gates: Gates
    newer_message: bool = False
    person_replied: bool = False
    person_active_at: datetime | None = None
    person_wait: timedelta = field(default=timedelta(minutes=10))
    in_active_hours: bool = True
    window_open: bool = True
    unheard_voice: bool = False


@dataclass(frozen=True)
class Reply:
    """Go."""


@dataclass(frozen=True)
class Wait:
    until: datetime


@dataclass(frozen=True)
class Stop:
    reason: StopReason


Decision = Reply | Wait | Stop


def decide(moment: Moment, *, sending: bool = False) -> Decision:
    """Step 3. `sending`: step 4, right before the reply leaves. A reply that was begun in time
    still goes out when the active hours end meanwhile."""
    if moment.newer_message:
        return Stop("superseded")
    if moment.person_replied:
        return Stop("human_replied")
    if moment.person_active_at and moment.person_active_at + moment.person_wait > moment.now:
        return Wait(moment.person_active_at + moment.person_wait)
    if closed := moment.gates.closed():
        return Stop(closed)
    if not moment.in_active_hours and not sending:
        return Stop("outside_active_hours")
    if not moment.window_open:
        return Stop("window_closed")
    if moment.unheard_voice:
        return Stop("voice_not_supported")
    return Reply()

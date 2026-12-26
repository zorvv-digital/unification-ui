"""One test per row of the tables in the design ("Reply rule")."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.ai.rule import Gates, Moment, Reply, Stop, Wait, decide, reply_at

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
MINUTE = timedelta(minutes=1)
WAIT = 10 * MINUTE
GATES = ["not_blocked", "connected", "agent_ready", "account_on", "platform_on", "chat_on"]
REASONS = [
    "business_blocked",
    "channel_disconnected",
    "agent_not_ready",
    "account_off",
    "platform_off",
    "chat_off",
]
OPEN = Gates(*[True] * 6)


def moment(**more) -> Moment:
    return Moment(**{"now": NOW, "gates": OPEN} | more)


def gates(**closed: bool) -> Gates:
    return Gates(**{name: closed.get(name, True) for name in GATES})


# Step 1


@pytest.mark.parametrize(("gate", "reason"), list(zip(GATES, REASONS, strict=True)))
def test_each_gate(gate: str, reason: str) -> None:
    assert gates(**{gate: False}).closed() == reason


def test_all_open() -> None:
    assert OPEN.closed() is None


@pytest.mark.parametrize("first", range(6))
def test_the_first_closed_gate_is_shown(first: int) -> None:
    assert gates(**dict.fromkeys(GATES[first:], False)).closed() == REASONS[first]


# Step 2


def at(delay: int = 7, human_first: int = 60, person: timedelta | None = None) -> timedelta:
    """How long after the message the AI replies."""
    active = NOW + person if person is not None else None
    seconds = timedelta(seconds=delay), timedelta(seconds=human_first)
    return reply_at(NOW, *seconds, active, WAIT) - NOW


def test_normal() -> None:
    assert at() == timedelta(seconds=60)


def test_longer_delay_than_human_first() -> None:
    assert at(delay=8, human_first=0) == timedelta(seconds=8)
    assert at(delay=0, human_first=0) == timedelta(0)


def test_person_was_active() -> None:
    assert at(person=-3 * MINUTE) == 7 * MINUTE
    assert at(person=-20 * MINUTE) == timedelta(seconds=60)


# Step 3


def test_all_open_replies() -> None:
    assert decide(moment()) == Reply()


@pytest.mark.parametrize(
    ("facts", "reason"),
    [
        ({"newer_message": True}, "superseded"),
        ({"person_replied": True}, "human_replied"),
        ({"gates": gates(chat_on=False)}, "chat_off"),
        ({"in_active_hours": False}, "outside_active_hours"),
        ({"window_open": False}, "window_closed"),
        ({"unheard_voice": True}, "voice_not_supported"),
    ],
    ids=str,
)
def test_each_check(facts: dict, reason: str) -> None:
    assert decide(moment(**facts)) == Stop(reason)


def test_person_is_active_now() -> None:
    typed = NOW - 4 * MINUTE
    assert decide(moment(person_active_at=typed)) == Wait(typed + WAIT)
    assert decide(moment(person_active_at=NOW - WAIT)) == Reply()


def test_order_of_the_checks() -> None:
    """The first one that applies is what the team sees."""
    everything = {
        "newer_message": True,
        "person_replied": True,
        "person_active_at": NOW,
        "gates": gates(account_on=False),
        "in_active_hours": False,
        "window_open": False,
        "unheard_voice": True,
    }
    found = []
    while everything:
        found.append(decide(moment(**everything)))
        everything.pop(next(iter(everything)))
    assert found == [
        Stop("superseded"),
        Stop("human_replied"),
        Wait(NOW + WAIT),
        Stop("account_off"),
        Stop("outside_active_hours"),
        Stop("window_closed"),
        Stop("voice_not_supported"),
    ]


# Step 4


@pytest.mark.parametrize(
    "facts",
    [
        {"newer_message": True},
        {"person_replied": True},
        {"person_active_at": NOW},
        *({"gates": gates(**{gate: False})} for gate in GATES),
    ],
    ids=str,
)
def test_checked_again_before_sending(facts: dict) -> None:
    assert decide(moment(**facts), sending=True) == decide(moment(**facts)) != Reply()


def test_active_hours_that_just_ended_dont_stop_a_reply() -> None:
    assert decide(moment(in_active_hours=False), sending=True) == Reply()

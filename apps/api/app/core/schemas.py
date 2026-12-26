"""Shapes that every feature uses."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, StringConstraints

from app.core.errors import validation_error

Channel = Literal["whatsapp", "instagram", "messenger"]
CHANNEL_NAMES = {"whatsapp": "WhatsApp", "instagram": "Instagram", "messenger": "Messenger"}


def Text(max_length: int) -> object:
    """A text that must not be empty; spaces around it are removed."""
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)
    ]


def changes(body: BaseModel, *required: str) -> dict[str, Any]:
    """What a PATCH sent. `required` fields may be left out, but not emptied with `null`."""
    values = body.model_dump(exclude_unset=True)
    empty = {name: "This can't be empty." for name in required if values.get(name, ...) is None}
    if empty:
        raise validation_error(empty)
    return values


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None
    """Send it as `cursor` for the next page; `null` = no more."""


class ErrorBody(BaseModel):
    error: str
    """Code for the program."""
    message: str
    """Show this text to the person."""
    fields: dict[str, str] | None = None
    """Text per form field."""


ERRORS: dict[int | str, dict[str, object]] = {
    "4XX": {"model": ErrorBody},
    422: {"model": ErrorBody},
}

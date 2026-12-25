"""Shapes that every feature uses."""

from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

Channel = Literal["whatsapp", "instagram", "messenger"]


def Text(max_length: int) -> object:
    """A text that must not be empty; spaces around it are removed."""
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=max_length)
    ]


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

"""Pages by position: `cursor` holds the last row's sort value and id, so new rows shift nothing."""

import base64
import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, Select, tuple_

from app.core.errors import validation_error

PAGE_SIZE = 50


def _encode(value: Any, id: UUID) -> str:
    if isinstance(value, datetime):
        value = value.isoformat()
    return base64.urlsafe_b64encode(json.dumps([value, str(id)]).encode()).decode()


def page_query(
    query: Select,
    sort: ColumnElement,
    id: ColumnElement,
    cursor: str | None,
    *,
    newest_first: bool = False,
) -> Select:
    """`sort` is never NULL. One row more than a page is read, to know if a next page exists."""
    if cursor:
        try:
            value, last_id = json.loads(base64.urlsafe_b64decode(cursor))
            if sort.type.python_type is datetime:
                value = datetime.fromisoformat(value)
            last = tuple_(value, UUID(last_id))
        except (ValueError, TypeError):
            raise validation_error({"cursor": "This page doesn't exist."}) from None
        position = tuple_(sort, id)
        query = query.where(position < last if newest_first else position > last)
    order = (sort.desc(), id.desc()) if newest_first else (sort, id)
    return query.order_by(*order).limit(PAGE_SIZE + 1)


def cut_page[T](rows: Sequence[T], position: Any) -> tuple[Sequence[T], str | None]:
    """The rows to show and the next cursor. `position(row)` gives (sort value, id)."""
    if len(rows) <= PAGE_SIZE:
        return rows, None
    rows = rows[:PAGE_SIZE]
    return rows, _encode(*position(rows[-1]))

"""Which model a business uses. Kept in the database (0003); the key is encrypted (T3)."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_sessionmaker
from app.core.secrets import WrongKey, decrypt, encrypt
from app.modules.ai.models import LlmSettings
from app.ports.llm import LlmError, Model


async def find_model(workspace_id: UUID) -> Model:
    """The business's own choice, or the default one. Raises an `LlmError` when no key is set."""
    async with get_sessionmaker()() as session:
        rows = await session.scalars(
            select(LlmSettings).where(
                (LlmSettings.workspace_id == workspace_id) | LlmSettings.workspace_id.is_(None)
            )
        )
        found = {row.workspace_id: row for row in rows}
    default = found.get(None)
    chosen = found.get(workspace_id) or default
    if chosen is None:
        raise LlmError("No AI model is set")
    key = chosen.api_key_encrypted
    if key is None and default and default.provider == chosen.provider:
        key = default.api_key_encrypted
    if key is None:
        raise LlmError(f"No key for {chosen.provider} is set")
    try:
        return Model(chosen.provider, chosen.model, decrypt(key), chosen.params)
    except WrongKey as error:
        raise LlmError(str(error)) from None


async def set_model(
    session: AsyncSession,
    workspace_id: UUID | None,
    *,
    provider: str,
    model: str,
    params: dict[str, Any] | None = None,
    key: str | None = None,
) -> None:
    """`workspace_id=None`: for every business without its own. No `key` keeps the old one."""
    row = await session.scalar(
        select(LlmSettings).where(LlmSettings.workspace_id.is_not_distinct_from(workspace_id))
    )
    if row is None:
        row = LlmSettings(workspace_id=workspace_id)
        session.add(row)
    elif row.provider != provider:
        row.api_key_encrypted = None  # a key of another provider is useless
    row.provider, row.model, row.params = provider, model, params or {}
    if key:
        row.api_key_encrypted = encrypt(key)
    await session.commit()

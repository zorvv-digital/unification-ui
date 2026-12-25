from uuid import UUID

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.channels.models import ChannelAccount


def account(workspace_id: str, **values: str) -> ChannelAccount:
    return ChannelAccount(
        workspace_id=UUID(workspace_id),
        type="whatsapp",
        external_id="1",
        display_name="Shop",
        **values,
    )


async def test_one_number_cant_be_in_two_businesses(people, session: AsyncSession) -> None:
    a, b = await people("Omar").new_workspace("A"), await people("Sara").new_workspace("B")
    session.add(account(a))
    await session.commit()
    session.add(account(b))
    with pytest.raises(IntegrityError, match="uq_channel_accounts_external"):
        await session.commit()


async def test_a_disconnected_number_can_move(people, session: AsyncSession) -> None:
    a, b = await people("Omar").new_workspace("A"), await people("Sara").new_workspace("B")
    session.add_all([account(a, status="disconnected"), account(b)])
    await session.commit()

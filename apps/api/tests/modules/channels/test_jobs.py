"""Daily checks, the import after connecting, and cleaning up."""

from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.secrets import decrypt
from app.modules.channels import jobs
from app.modules.channels.models import ChannelAccount, MetaConnectSession, WebhookEvent
from tests.meta import PretendMeta, connected, refusal

OK = {"success": True}
NOBODY: dict = {"data": []}
OURS = {"data": [{"id": "1234567890"}]}
APPS = "/v27.0/1122/subscribed_apps"


async def fresh(session: AsyncSession, account: ChannelAccount) -> ChannelAccount:
    session.expire_all()
    return await session.get_one(ChannelAccount, account.id)


def in_days(days: float) -> datetime:
    return datetime.now(UTC) + timedelta(days=days)


async def test_ig_refresh(meta: PretendMeta, a: str, session: AsyncSession) -> None:
    soon = await connected(a, "instagram", "1", token_expires_at=in_days(6))
    later = await connected(a, "instagram", "2", token_expires_at=in_days(8))
    meta.answers = {
        "GET /refresh_access_token": {"access_token": "new", "expires_in": 5184000},
    }
    await jobs.refresh_instagram_tokens()
    assert len(meta.calls) == 1
    soon, later = await fresh(session, soon), await session.get(ChannelAccount, later.id)
    assert decrypt(soon.token_encrypted) == "new"
    assert soon.token_expires_at > in_days(59)
    assert decrypt(later.token_encrypted) == "token"


async def test_ig_refresh_refused(
    meta: PretendMeta, a: str, session: AsyncSession, alerts: list
) -> None:
    ended = await connected(a, "instagram", "1", token_expires_at=in_days(1))
    meta.answers = {"GET /refresh_access_token": refusal(190)}
    await jobs.refresh_instagram_tokens()
    assert (await fresh(session, ended)).status == "needs_reauth"
    assert len(alerts) == 1


async def test_token_stopped_silently(
    meta: PretendMeta, a: str, session: AsyncSession, alerts: list
) -> None:
    account = await connected(a, "messenger", "1122")
    meta.answers = {f"GET {APPS}": refusal(190)}
    await jobs.check_channels()
    await jobs.check_channels()
    account = await fresh(session, account)
    assert (account.status, account.lost_reason) == ("needs_reauth", "token_invalid")
    assert alerts == [(a, "channel_disconnected", {"channel": "messenger"})]


async def test_subscription_restored(
    meta: PretendMeta, a: str, session: AsyncSession, alerts: list
) -> None:
    account = await connected(a, "messenger", "1122")
    meta.answers = {f"GET {APPS}": [NOBODY, OURS], f"POST {APPS}": OK}
    await jobs.check_channels()
    assert (await fresh(session, account)).status == "connected"
    meta.answers[f"GET {APPS}"] = [NOBODY, NOBODY]
    await jobs.check_channels()
    account = await fresh(session, account)
    assert (account.status, account.lost_reason) == ("needs_reauth", "webhook_not_ready")
    assert len(alerts) == 1


async def test_meta_being_down_is_no_lost_connection(
    meta: PretendMeta, a: str, session: AsyncSession, alerts: list
) -> None:
    account = await connected(a, "messenger", "1122")
    meta.answers = {f"GET {APPS}": lambda _: httpx.Response(503)}
    await jobs.check_channels()
    assert (await fresh(session, account)).status == "connected"
    assert alerts == []


async def test_quality_is_read_every_day(meta: PretendMeta, a: str, session: AsyncSession) -> None:
    account = await connected(a, "whatsapp", "1099", waba_id="1023", quality_rating="GREEN")
    ours = {"data": [{"whatsapp_business_api_data": {"id": "1234567890"}}]}
    number = {"id": "1099", "display_phone_number": "+971 50", "quality_rating": "RED"}
    meta.answers = {"GET /v27.0/1023/subscribed_apps": ours, "GET /v27.0/1099": number}
    await jobs.check_channels()
    assert (await fresh(session, account)).quality_rating == "RED"


async def test_import_after_connecting(meta: PretendMeta, a: str) -> None:
    account = await connected(a, "whatsapp", "1099", history_import_status="pending")
    meta.answers = {"POST /v27.0/1099/smb_app_data": {"request_id": "1"}}
    for what, sync_type in (("contacts", "smb_app_state_sync"), ("history", "history")):
        await jobs.coexistence_sync(channel_id=str(account.id), what=what)
        assert meta.body() == {"messaging_product": "whatsapp", "sync_type": sync_type}


async def test_import_failed(meta: PretendMeta, a: str, session: AsyncSession) -> None:
    account = await connected(a, "whatsapp", "1099", history_import_status="pending")
    await jobs._import_failed(str(account.id), "contacts")
    assert (await fresh(session, account)).history_import_status == "pending"
    await jobs._import_failed(str(account.id), "history")
    assert (await fresh(session, account)).history_import_status == "failed"


async def test_old_webhooks_are_deleted(session: AsyncSession) -> None:
    def event(name: str, **values: object) -> WebhookEvent:
        return WebhookEvent(object="page", body_sha256=name, payload={}, **values)

    session.add_all(
        [
            event("old", processed_at=in_days(-31)),
            event("recent", processed_at=in_days(-29)),
            event("failed", received_at=in_days(-31), error="RuntimeError"),
        ]
    )
    await session.commit()
    await jobs.cleanup_webhook_events()
    left = await session.scalars(select(WebhookEvent.body_sha256))
    assert set(left) == {"recent", "failed"}


async def test_ended_connect_sessions_are_deleted(omar, a: str, session: AsyncSession) -> None:
    for days in (-1, 1):
        session.add(
            MetaConnectSession(
                workspace_id=a,
                user_id=omar.id,
                kind="messenger",
                state=str(days),
                expires_at=in_days(days),
            )
        )
    await session.commit()
    await jobs.cleanup_connect_sessions()
    assert await session.scalar(select(func.count()).select_from(MetaConnectSession)) == 1

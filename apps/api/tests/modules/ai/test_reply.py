"""The AI answers a customer: when, with what, and when not."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.registry import get_storage
from app.core.config import get_settings
from app.modules.ai import jobs
from app.modules.ai.models import AiDebugLog, AiPlatformSwitch, AiRun
from app.modules.channels.models import ChannelAccount
from app.modules.identity.models import Workspace
from app.modules.inbox.jobs import download_media, send_message
from app.modules.inbox.models import Conversation, Message
from app.modules.plans.models import UsageEvent
from app.ports.llm import LlmError
from tests.ai import PlannedAi, change_controls, planned, said, think, turn_on
from tests.chats import DAY, HOUR, ago, customer, leaves, messages, only_chat, reply, sent
from tests.conftest import running_workers
from tests.helpers import eventually
from tests.people import Person

MINUTE = timedelta(minutes=1)
PNG = b"\x89PNG\r\n\x1a\n picture"


async def reason(who: Person, wid: str) -> str | None:
    return (await only_chat(who, wid))["ai"]["reason_text"]


async def change_chat(wid: str, session: AsyncSession, **values) -> None:
    await session.execute(
        update(Conversation).where(Conversation.workspace_id == UUID(wid)).values(**values)
    )
    await session.commit()


# When


async def test_normal(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, delay_min_s=5, delay_max_s=10, human_first_s=60)
    wrote_at = datetime.now(UTC)
    await (await customer(a)).writes("How much is it?", at=wrote_at)
    [(_, at)] = await planned()
    assert at - wrote_at == timedelta(seconds=60)
    ai.will("AED 100.")
    await think()
    chat = await only_chat(omar, a)
    assert await said(omar, a, chat["id"]) == ["AED 100."]
    assert chat["waiting_since"] is None
    assert chat["ai"] == {
        "chat_switch": True,
        "effective": True,
        "reason": None,
        "reason_text": None,
        "failed": False,
        "handover": None,
    }


async def test_random_delay(a: str) -> None:
    await turn_on(a, delay_min_s=5, delay_max_s=10)
    wrote_at = datetime.now(UTC)
    for name in ("Sara", "Khalid", "Lina"):
        await (await customer(a, name=name)).writes("Hi", at=wrote_at)
    waits = {(at - wrote_at).total_seconds() for _, at in await planned()}
    assert len(waits) == 3
    assert all(5 <= wait <= 10 for wait in waits)


async def test_it_leaves_through_the_channel(omar: Person, a: str, workers: None) -> None:
    """With the real jobs and the pretend AI: nothing here is planned by the test."""
    await turn_on(a)
    before = len(sent())
    await (await customer(a)).writes("Hi")
    await eventually(lambda: len(sent()) == before + 1)
    assert "test AI" in sent()[-1][2].text


async def test_server_restart(omar: Person, a: str, ai: PlannedAi) -> None:
    ai.will("Here I am.")
    await turn_on(a, human_first_s=1)
    async with running_workers():
        await (await customer(a)).writes("Hi")
        assert await planned()
    chat = await only_chat(omar, a)
    assert await said(omar, a, chat["id"]) == []

    async def replied() -> bool:
        return await said(omar, a, chat["id"]) == ["Here I am."]

    async with running_workers():
        await eventually(replied)


async def test_several_messages(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    sara = await customer(a)
    same_second = datetime.now(UTC).replace(microsecond=0)
    for words in ("Hi", "do you have", "the blue one?"):
        await sara.writes(words, at=same_second)
    ai.will("Yes, we do.")
    await think()
    chat = await only_chat(omar, a)
    assert await said(omar, a, chat["id"]) == ["Yes, we do."]
    [asked] = ai.inputs
    assert "the blue one?" in asked.messages[-1].text
    assert len(asked.messages) == 3


async def test_a_reaction_asks_nothing(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    sara = await customer(a)
    await sara.writes("Is it blue?")
    await sara.writes("👍", type="reaction")
    ai.will("Yes.")
    await think()
    assert await said(omar, a, (await only_chat(omar, a))["id"]) == ["Yes."]
    assert "👍" in ai.inputs[0].messages[-1].text


# People first


async def test_person_replies_first(omar: Person, sara: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await leaves(await reply(sara, a, chat["id"], "Hello!"))
    await think()
    assert ai.inputs == []
    assert await reason(omar, a) == "AI didn't reply: Sara replied."


async def test_salesperson_was_replying(omar: Person, sara: Person, a: str, ai: PlannedAi) -> None:
    """They answered while the AI was already waiting for them."""
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await sara.post(f"/workspaces/{a}/conversations/{chat['id']}/typing")
    await think()
    assert await reason(omar, a) == "AI is waiting: Sara was typing."
    await reply(sara, a, chat["id"], "Hello!")
    await think()
    assert ai.inputs == []
    assert await reason(omar, a) == "AI didn't reply: Sara replied."


async def test_person_replies_on_the_phone(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("Hi", at=ago(MINUTE))
    await lina.writes("Hello from the shop", from_phone_app=True)
    await think()
    assert ai.inputs == []
    assert await reason(omar, a) == "AI didn't reply: someone on the phone replied."


async def test_a_reply_that_failed_is_no_reply(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    await leaves(await reply(omar, a, chat["id"], "fail"))
    [(message_id, _)] = await planned()
    await think()
    # The person was here just now, so the AI waits for them, and then answers.
    [(again, at)] = await planned()
    assert again == message_id
    assert timedelta(minutes=9) < at - datetime.now(UTC) <= timedelta(minutes=10)
    assert await reason(omar, a) == "AI is waiting: Omar was replying."


async def test_person_was_active(omar: Person, a: str, session: AsyncSession) -> None:
    """Someone wrote 3 minutes before the new message and doesn't answer it."""
    await turn_on(a, human_first_s=60)
    lina = await customer(a)
    await lina.writes("Hi", at=ago(5 * MINUTE))
    chat = await only_chat(omar, a)
    answer = await reply(omar, a, chat["id"], "Hello!")
    replied_at = ago(3 * MINUTE)
    await session.execute(
        update(Message).where(Message.id == UUID(answer.json()["id"])).values(sent_at=replied_at)
    )
    await session.commit()
    await lina.writes("And in blue?")
    _, at = (await planned())[-1]
    assert at == replied_at + 10 * MINUTE
    assert await reason(omar, a) == "AI is waiting: Omar was replying."


async def test_typing(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    """Someone typed after the message came: the AI looks again 10 minutes after that."""
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    typing = f"/workspaces/{a}/conversations/{chat['id']}/typing"
    assert (await omar.post(typing)).status_code == 204
    await think()
    assert ai.inputs == []
    assert await reason(omar, a) == "AI is waiting: Omar was typing."
    [(_, at)] = await planned()
    typed_at = await session.scalar(select(Conversation.last_typing_at))
    assert at == typed_at + 10 * MINUTE

    await change_chat(a, session, last_typing_at=ago(11 * MINUTE))
    ai.will("Hello!")
    await think()
    assert await said(omar, a, chat["id"]) == ["Hello!"]
    assert await reason(omar, a) is None


# Checked again right before sending


async def test_switched_off_while_writing(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    ai.will("Too late", meanwhile=lambda: change_controls(a, enabled=False))
    await think()
    chat = await only_chat(omar, a)
    assert await said(omar, a, chat["id"]) == []
    assert chat["ai"]["reason_text"] == "AI is off for the whole business in Settings."
    assert chat["waiting_since"]


async def test_new_message_during_run(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("Hi")
    ai.will("First", meanwhile=lambda: lina.writes("I mean the blue one"))
    ai.will("Both")
    await think()
    await think()
    assert await said(omar, a, (await only_chat(omar, a))["id"]) == ["Both"]


async def test_person_replies_during_run(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    chat = await only_chat(omar, a)
    calls = [("handover", {"reason": "other", "message": "x"})]
    ai.will("Too late", calls=calls, meanwhile=lambda: reply(omar, a, chat["id"], "Hello!"))
    await think()
    chat = await only_chat(omar, a)
    assert await said(omar, a, chat["id"]) == []
    assert chat["ai"]["reason_text"] == "AI didn't reply: Omar replied."
    assert chat["ai"]["handover"] is None


async def test_the_customer_writes_while_the_ai_sends(a: str, omar: Person, ai: PlannedAi) -> None:
    """Both change the same chat; neither may fail."""
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("Hi")
    for _ in range(5):
        ai.will("Hello")
        await asyncio.gather(think(), *(lina.writes(str(n)) for n in range(3)))
    assert (await only_chat(omar, a))["ai"]["failed"] is False


# What the customer gets


async def test_at_most_2_messages_of_300(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Tell me everything")
    ai.will("One sentence. " * 40, "Short.", "A third one.")
    await think()
    first, second = await said(omar, a, (await only_chat(omar, a))["id"])
    assert len(first) <= 300 and first.endswith("sentence.")
    assert second == "Short."


async def test_price_list(omar: Person, a: str, ai: PlannedAi) -> None:
    """The file leaves after the text, as a copy: deleting it in Knowledge changes nothing here."""
    await turn_on(a)
    pdf = b"%PDF-1.7 prices"
    file = (
        await omar.post(f"/workspaces/{a}/files", files={"file": ("Price list.pdf", pdf)})
    ).json()
    await (await customer(a)).writes("Can you send the price list?")
    ai.will("Here it is.", calls=[("send_file", {"file_id": file["id"]})])
    await think()
    assert (await omar.delete(f"/workspaces/{a}/files/{file['id']}")).is_success
    chat = await only_chat(omar, a)
    newest, text, _ = await messages(omar, a, chat["id"])
    assert text["text"] == "Here it is."
    assert (newest["type"], newest["attachment"]["name"]) == ("document", "Price list.pdf")
    await send_message(text["id"])
    await send_message(newest["id"])
    assert sent()[-1][2].file.data == pdf


async def test_a_dropped_reply_sends_no_file(
    omar: Person, a: str, ai: PlannedAi, monkeypatch: pytest.MonkeyPatch
) -> None:
    await turn_on(a)
    upload = {"file": ("Price list.pdf", b"%PDF-1.7 prices")}
    file = (await omar.post(f"/workspaces/{a}/files", files=upload)).json()
    await (await customer(a)).writes("Can you send the price list?")
    ai.will(
        "Here it is.",
        calls=[("send_file", {"file_id": file["id"]})],
        meanwhile=lambda: change_controls(a, enabled=False),
    )
    deleted: list[str] = []
    real_delete = get_storage().delete

    async def delete(key: str) -> None:
        deleted.append(key)
        await real_delete(key)

    monkeypatch.setattr(get_storage(), "delete", delete)
    await think()
    chat = await only_chat(omar, a)
    assert len(await messages(omar, a, chat["id"])) == 1
    assert len(deleted) == 1  # the copy; the business still has its file
    assert (
        await omar.client.get((await omar.get(f"/workspaces/{a}/files")).json()["items"][0]["url"])
    ).is_success


async def test_a_job_that_runs_twice_answers_once(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    [(message_id, _)] = await planned()
    ai.will("Hello")
    await jobs.reply(message_id)
    await jobs.reply(message_id)
    assert await said(omar, a, (await only_chat(omar, a))["id"]) == ["Hello"]


# Pictures and voice


async def test_image(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    await turn_on(a)
    await get_storage().save("test-media/blue.png", PNG, "image/png")
    media = {"ref": "test-media/blue.png", "mime": "image/png"}
    await (await customer(a)).writes("do you have this?", type="image", media=media)
    ai.will("Yes!")
    await think()  # the picture is still on its way
    assert ai.inputs == []
    chat = await only_chat(omar, a)
    [message] = await messages(omar, a, chat["id"])
    file_id = await session.scalar(text("SELECT id FROM attachments"))
    await download_media(str(file_id))
    await think()
    [asked] = ai.inputs[0].messages
    assert "do you have this?" in asked.text
    assert [(image.data, image.mime) for image in asked.images] == [(PNG, "image/png")]
    assert await said(omar, a, chat["id"]) == ["Yes!"]


async def test_voice_note(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    await (await customer(a)).writes(type="audio")
    await think()
    assert ai.inputs == []
    chat = await only_chat(omar, a)
    assert chat["ai"]["reason_text"] == "AI can't listen to voice notes yet."
    assert chat["waiting_since"]


async def test_voice_note_with_a_speech_provider(
    omar: Person, a: str, ai: PlannedAi, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Later: only a provider is plugged in, nothing else changes."""

    class Speech:
        async def transcribe(self, audio: bytes, mime: str) -> str:
            return f"How much is delivery? ({audio.decode()}, {mime})"

    monkeypatch.setattr(jobs, "get_speech_to_text", Speech)
    await turn_on(a)
    await get_storage().save("test-media/voice.ogg", b"sound", "audio/ogg")
    media = {"ref": "test-media/voice.ogg", "mime": "audio/ogg"}
    await (await customer(a)).writes(type="audio", media=media)
    await download_media(str(await session.scalar(text("SELECT id FROM attachments"))))
    ai.will("AED 20.")
    await think()
    [asked] = ai.inputs[0].messages
    assert "[Voice message] How much is delivery? (sound, audio/ogg)" in asked.text
    assert await said(omar, a, (await only_chat(omar, a))["id"]) == ["AED 20."]


# What the AI reads


async def test_what_the_ai_reads(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a)
    base = f"/workspaces/{a}"
    city = (await omar.post(f"{base}/contact-fields", {"label": "City"})).json()
    lina = await customer(a, name="Lina")
    quoted = await lina.writes("I like the red one", at=ago(HOUR))
    chat = await only_chat(omar, a)
    contact = f"{base}/contacts/{chat['contact']['id']}"
    await omar.patch(contact, {"fields": {city["id"]: "Dubai"}})
    await omar.post(f"{base}/conversations/{chat['id']}/notes", {"text": "Difficult customer"})
    await lina.writes("Is this in size L?", reply_to_external_id=quoted)
    ai.will("Yes.")
    await think()
    [asked] = ai.inputs
    assert str(asked.workspace_id) == a
    assert "Name: Lina\nCity: Dubai" in asked.prompt
    assert "97150" not in asked.prompt
    everything = str([one.text for one in asked.messages])
    assert "Difficult" not in everything
    assert '[About the message "I like the red one"] Is this in size L?' in everything


async def test_not_opened(omar: Person, a: str, ai: PlannedAi) -> None:
    """The AI knows that the FAQ is there. Its text only comes when the AI opens it."""
    await turn_on(a)
    faq = {"name": "FAQ", "description": "Delivery", "body": "Delivery costs AED 20."}
    await omar.post(f"/workspaces/{a}/instructions", faq)
    await (await customer(a)).writes("hi")
    ai.will("Hello!")
    await think()
    assert '"FAQ": Delivery' in ai.inputs[0].prompt
    assert "AED 20" not in ai.inputs[0].prompt


async def test_only_the_last_30_messages(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, enabled=False)
    lina = await customer(a)
    for number in range(33):
        await lina.writes(f"message {number}", at=ago((40 - number) * MINUTE))
    await change_controls(a, enabled=True)
    await lina.writes("the last one")
    ai.will("Yes.")
    await think()
    read = [one.text for one in ai.inputs[0].messages]
    assert len(read) == 30
    assert "message 4" in read[0]
    assert "the last one" in read[-1]


# The other gates


@pytest.mark.parametrize(
    ("close", "text"),
    [
        ("blocked", "Your account is blocked. Contact us."),
        ("disconnected", "WhatsApp is disconnected. Reconnect in Channels."),
        ("agent", "The AI agent isn't set up yet. Open the Playground."),
        ("account", "AI is off for the whole business in Settings."),
        ("platform", "AI is off for all WhatsApp chats in Settings."),
        ("chat", "AI is off in this chat."),
    ],
)
async def test_any_closed_gate(
    omar: Person, a: str, ai: PlannedAi, session: AsyncSession, close: str, text: str
) -> None:
    """The team sees why; the customer gets nothing."""
    await turn_on(a, without_agent=close == "agent", enabled=close != "account")
    lina = await customer(a)
    await lina.writes("Hi", at=ago(HOUR))
    await think()
    ai.inputs.clear()
    if close == "platform":
        session.add(AiPlatformSwitch(workspace_id=UUID(a), platform="whatsapp", enabled=False))
    elif close == "chat":
        await change_chat(a, session, ai_enabled=False)
    elif close == "blocked":
        await session.execute(update(Workspace).values(status="blocked"))
    await session.commit()
    await lina.writes("Hello?")
    if close == "disconnected":  # nothing arrives any more; an earlier message may still wait
        await session.execute(update(ChannelAccount).values(status="needs_reauth"))
        await session.commit()
    await think()
    assert ai.inputs == []
    run = await session.scalar(select(AiRun).order_by(AiRun.created_at.desc()).limit(1))
    assert run.status == "not_replied"
    if close == "blocked":  # the team can't open the app at all now
        await session.execute(update(Workspace).values(status="active"))
        await session.commit()
        assert run.reason == "business_blocked"
        return
    chat = await only_chat(omar, a)
    assert (chat["ai"]["reason_text"], chat["ai"]["effective"]) == (text, False)
    assert run.reason == chat["ai"]["reason"]


async def test_no_late_replies(omar: Person, a: str, ai: PlannedAi) -> None:
    await turn_on(a, enabled=False)
    lina = await customer(a)
    await lina.writes("Hi")
    await change_controls(a, enabled=True)
    assert await planned() == []
    await lina.writes("Still there?")
    ai.will("Yes!")
    await think()
    assert await said(omar, a, (await only_chat(omar, a))["id"]) == ["Yes!"]


async def test_window_closed(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    """The job was held up for a day."""
    await turn_on(a)
    await (await customer(a)).writes("Hi", at=ago(DAY + HOUR))
    await think()
    assert ai.inputs == []
    assert await reason(omar, a) == "AI can't reply: 24 hours passed."


async def test_imported_old_chats_get_no_reply(a: str) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Old", at=ago(HOUR), is_history=True)
    assert await planned() == []


async def test_other_business(omar: Person, a: str, b: str, ai: PlannedAi) -> None:
    """Each business has its own switches, agent and data."""
    await turn_on(b)
    await (await customer(a)).writes("Hi")
    assert await planned() == []
    assert await reason(omar, a) == "The AI agent isn't set up yet. Open the Playground."


# Usage and debug log


async def test_usage(omar: Person, a: str, ai: PlannedAi, session: AsyncSession) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    ai.will("Hello", "How can I help?")
    await think()
    [event] = await session.scalars(select(UsageEvent))
    assert (event.kind, event.model) == ("ai_reply", "fake/test-ai")
    assert (event.tokens_in, event.tokens_out, str(event.workspace_id)) == (100, 20, a)
    [run] = await session.scalars(select(AiRun))
    assert (run.status, run.provider, run.model) == ("replied", "fake", "test-ai")
    assert event.ref_id == run.id


async def test_a_dropped_reply_is_no_usage(a: str, ai: PlannedAi, session: AsyncSession) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    ai.will("x", meanwhile=lambda: change_controls(a, enabled=False))
    await think()
    assert await session.scalar(select(func.count(UsageEvent.id))) == 0
    [run] = await session.scalars(select(AiRun))
    assert (run.reason, run.tokens_in) == ("account_off", 100)  # paid for, so still written down


async def test_debug_log_off(a: str, ai: PlannedAi, session: AsyncSession) -> None:
    await turn_on(a)
    await (await customer(a)).writes("Hi")
    ai.will("Hello")
    await think()
    assert await session.scalar(select(func.count(AiDebugLog.id))) == 0


async def test_debug_log_on(
    a: str, ai: PlannedAi, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "ai_debug_log", True)
    await turn_on(a)
    lina = await customer(a)
    await lina.writes("Is it blue?")
    ai.will("Yes", calls=[("search_products", {"query": "blue", "category": None})])
    await think()
    await lina.writes("Sure?")
    ai.will(error=LlmError("down"))
    with pytest.raises(LlmError):
        await think()
    good, bad = [
        log.payload
        for log in await session.scalars(select(AiDebugLog).order_by(AiDebugLog.created_at))
    ]
    assert good["reply"] == ["Yes"]
    assert good["calls"][0]["name"] == "search_products"
    assert "Is it blue?" in good["messages"][0]["text"]
    assert (bad["error"], bad["reply"]) == ("LlmError", None)


async def test_debug_log_cleanup(
    a: str, ai: PlannedAi, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "ai_debug_log", True)
    await turn_on(a)
    for name in ("Old", "New"):
        await (await customer(a, name=name)).writes(name)
        ai.will("Hello")
        await think()
    await session.execute(
        update(AiDebugLog)
        .where(AiDebugLog.payload["messages"].astext.contains("Old"))
        .values(created_at=ago(15 * DAY))
    )
    await session.commit()
    await jobs.cleanup_debug_log()
    [left] = await session.scalars(select(AiDebugLog))
    assert "New" in str(left.payload["messages"])

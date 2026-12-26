"""Turns Meta's webhooks into our own shape. Shapes: Meta's webhook reference pages."""

from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from typing import Any

from app.adapters.meta.client import error_for
from app.ports.channel import (
    AccountChange,
    HistoryProgress,
    InboundEvent,
    InboundMessage,
    Location,
    Media,
    MessageDeleted,
    PhonebookEntry,
    Recipient,
    StatusUpdate,
)

Json = dict[str, Any]
HISTORY_NOT_SHARED = 2593109
_WA_MEDIA = ("image", "video", "audio", "document", "sticker")
_WA_STATUS = {
    "sent": "sent",
    "delivered": "delivered",
    "read": "read",
    "played": "read",
    "failed": "failed",
    # In the history
    "pending": "sent",
    "error": "failed",
}
_MEDIA = {
    "image": ("image", "image/jpeg"),
    "video": ("video", "video/mp4"),
    "audio": ("audio", "audio/mp4"),
    "file": ("document", "application/octet-stream"),
}


def read_event(payload: Json, own_app_ids: Iterable[str]) -> InboundEvent:
    """`own_app_ids`: what our own app sent comes back as an echo, and we already have it."""
    event = InboundEvent()
    for entry in payload.get("entry", []):
        if payload.get("object") == "whatsapp_business_account":
            for change in entry.get("changes", []):
                _whatsapp(event, entry["id"], change["field"], change.get("value") or {})
        elif payload.get("object") in ("instagram", "page"):
            type = "instagram" if payload["object"] == "instagram" else "messenger"
            items = entry.get("messaging") or []
            for item in items:
                _messaging(event, type, entry["id"], item, set(own_app_ids))
            if not items:
                event.unhandled = True
        else:
            event.unhandled = True
    return event


def _seconds(timestamp: str | int) -> datetime:
    return datetime.fromtimestamp(int(timestamp), UTC)


def _milliseconds(timestamp: int) -> datetime:
    return datetime.fromtimestamp(int(timestamp) / 1000, UTC)


# WhatsApp


def _whatsapp(event: InboundEvent, waba_id: str, field: str, value: Json) -> None:
    number = value.get("metadata", {}).get("phone_number_id", "")
    if field == "messages":
        for message in value.get("messages", []):
            _wa_message(event, number, message, _wa_customer(value, message, "from"))
        event.statuses += _wa_statuses(number, value)
    elif field == "smb_message_echoes":
        for message in value.get("message_echoes", []):
            customer = _wa_customer(value, message, "to")
            _wa_message(event, number, message, customer, from_phone_app=True)
    elif field == "history":
        _wa_history(event, number, value)
    elif field == "smb_app_state_sync":
        event.phonebook += _wa_phonebook(number, value)
    elif field == "account_update":
        change = _wa_account(waba_id, value)
        if change:
            event.accounts.append(change)
        else:
            event.unhandled = True
    elif field == "phone_number_quality_update":
        limit = value.get("max_daily_conversations_per_business") or value.get("current_limit")
        event.accounts.append(
            AccountChange(
                waba_id=waba_id,
                phone=_digits(value.get("display_phone_number")),
                event="limit",
                messaging_limit_tier=limit,
            )
        )
    else:
        event.unhandled = True


def _digits(phone: str | None) -> str | None:
    return "".join(filter(str.isdigit, phone or "")) or None


def _wa_customer(value: Json, message: Json, side: str) -> Recipient:
    """The phone, the BSUID or both. The names are in a list next to the messages."""
    wa_id, bsuid = _digits(message.get(side)), message.get(f"{side}_user_id")
    about: Json = {}
    for contact in value.get("contacts", []):
        same_id = bsuid and contact.get("user_id") == bsuid
        if same_id or (wa_id and _digits(contact.get("wa_id")) == wa_id):
            about = contact
    profile = about.get("profile", {})
    return Recipient(
        wa_id=wa_id or _digits(about.get("wa_id")),
        bsuid=bsuid or about.get("user_id"),
        name=profile.get("name"),
        username=profile.get("username"),
    )


def _wa_message(
    event: InboundEvent, number: str, message: Json, customer: Recipient, **more: Any
) -> None:
    kind = message.get("type", "unsupported")
    about = {"account_type": "whatsapp", "account_external_id": number}
    if kind == "revoke":
        original = message["revoke"]["original_message_id"]
        event.deleted.append(MessageDeleted(**about, external_id=original))
        return
    if kind == "system" or not (customer.wa_id or customer.bsuid):
        return  # "changed their number" and the like: the customer wrote nothing
    event.messages.append(
        InboundMessage(
            **about,
            external_id=message["id"],
            customer=customer,
            sent_at=_seconds(message["timestamp"]),
            **{"reply_to_external_id": message.get("context", {}).get("id")}
            | _wa_content(kind, message)
            | more,
        )
    )


def _wa_content(kind: str, message: Json) -> Json:
    content = message.get(kind) or {}
    if kind == "text":
        return {"type": "text", "text": content.get("body")}
    if kind in _WA_MEDIA:
        return {
            "type": kind,
            "text": content.get("caption"),
            "media": Media(
                ref=content["id"],
                mime=content.get("mime_type", "application/octet-stream"),
                filename=content.get("filename"),
            ),
        }
    if kind == "location":
        place = [content.get("name"), content.get("address")]
        return {
            "type": "location",
            "text": ", ".join(filter(None, place)) or None,
            "location": Location(latitude=content["latitude"], longitude=content["longitude"]),
        }
    if kind == "reaction":
        return {
            "type": "reaction",
            "text": content.get("emoji") or None,  # none: taken back
            "reply_to_external_id": content.get("message_id"),
        }
    if kind == "button":
        return {"type": "text", "text": content.get("text")}
    if kind == "interactive":
        chosen = content.get(content.get("type", ""), {}).get("title")
        return {"type": "text" if chosen else "unsupported", "text": chosen}
    if kind == "edit":
        # The first text stays; the new one is shown as an answer to it.
        new = content.get("message", {})
        kinds = [name for name in ("text", *_WA_MEDIA) if name in new]
        text = kinds and (new[kinds[0]].get("body") or new[kinds[0]].get("caption"))
        return {
            "type": "text" if text else "unsupported",
            "text": text or None,
            "reply_to_external_id": content.get("original_message_id"),
        }
    return {"type": "unsupported"}


def _wa_statuses(number: str, value: Json) -> Iterator[StatusUpdate]:
    for update in value.get("statuses", []):
        status = _WA_STATUS.get(update.get("status"))
        if status:
            errors = update.get("errors") or [{}]
            yield StatusUpdate(
                account_type="whatsapp",
                account_external_id=number,
                external_id=update["id"],
                status=status,
                error_code=error_for(400, errors[0].get("code"), None, "").code
                if status == "failed"
                else None,
            )


def _wa_history(event: InboundEvent, number: str, value: Json) -> None:
    own = _digits(value.get("metadata", {}).get("display_phone_number"))
    for part in value.get("history", []):
        for error in part.get("errors", []):
            declined = error.get("code") == HISTORY_NOT_SHARED
            event.history.append(
                HistoryProgress(
                    account_external_id=number, status="not_shared" if declined else "failed"
                )
            )
        for thread in part.get("threads", []):
            about = thread.get("context", {})
            customer = Recipient(
                wa_id=_digits(about.get("wa_id") or thread.get("id")),
                bsuid=about.get("user_id"),
                username=about.get("username"),
            )
            for message in thread.get("messages", []):
                ours = "to" in message or _digits(message.get("from")) == own
                state = message.get("history_context", {}).get("status", "").lower()
                _wa_message(
                    event,
                    number,
                    message,
                    customer,
                    from_phone_app=ours,
                    status=_WA_STATUS.get(state, "sent"),
                    is_history=True,
                    media_follows=message.get("type") == "media_placeholder",
                )
        if "progress" in part.get("metadata", {}):
            done = part["metadata"]["progress"] >= 100
            event.history.append(
                HistoryProgress(account_external_id=number, status="done" if done else "running")
            )
    # The files of the last two weeks come afterwards, one message each.
    for list_name, side in (("messages", "from"), ("message_echoes", "to")):
        for message in value.get(list_name, []):
            ours = side == "to" or _digits(message.get("from")) == own
            customer = _wa_customer(value, message, "to" if ours else "from")
            _wa_message(event, number, message, customer, from_phone_app=ours, is_history=True)


def _wa_phonebook(number: str, value: Json) -> Iterator[PhonebookEntry]:
    for item in value.get("state_sync", []):
        contact = item.get("contact", {})
        phone, bsuid = _digits(contact.get("phone_number")), contact.get("user_id")
        # Removed from the phone: the chats and the customer stay with us.
        if item.get("type") == "contact" and item.get("action") != "remove" and (phone or bsuid):
            yield PhonebookEntry(
                account_external_id=number,
                customer=Recipient(
                    wa_id=phone,
                    bsuid=bsuid,
                    name=contact.get("full_name") or contact.get("first_name"),
                    username=contact.get("username"),
                ),
            )


def _wa_account(waba_id: str, value: Json) -> AccountChange | None:
    event = value.get("event")
    waba_id = value.get("waba_info", {}).get("waba_id") or waba_id
    ban = value.get("ban_info", {}).get("waba_ban_state")
    if event in ("PARTNER_REMOVED", "ACCOUNT_OFFBOARDED", "PARTNER_APP_UNINSTALLED"):
        reason = value.get("disconnection_info", {}).get("reason") or event
        return AccountChange(waba_id=waba_id, event="lost", reason=reason.lower())
    if event == "ACCOUNT_DELETED" or (event == "DISABLED_UPDATE" and ban == "DISABLE"):
        reason = "banned" if ban else "account_deleted"
        return AccountChange(waba_id=waba_id, event="lost", reason=reason)
    if event == "ACCOUNT_RECONNECTED" or (event == "DISABLED_UPDATE" and ban == "REINSTATE"):
        return AccountChange(waba_id=waba_id, event="back")
    return None


# Instagram and Messenger


def _messaging(
    event: InboundEvent, type: str, account_id: str, item: Json, own_app_ids: set[str]
) -> None:
    about = {"account_type": type, "account_external_id": account_id}
    message = item.get("message", {})
    echo = bool(message.get("is_echo"))
    if echo and str(message.get("app_id", "")) in own_app_ids:
        return
    person = item.get("recipient" if echo else "sender", {}).get("id")
    if not person or person == account_id:
        event.unhandled = True
        return
    at = item.get("timestamp")

    def add(external_id: str, **content: Any) -> None:
        event.messages.append(
            InboundMessage(
                **about,
                external_id=external_id,
                customer=Recipient(external_id=person),
                from_phone_app=echo,
                sent_at=_milliseconds(at),
                **content,
            )
        )

    if message:
        if message.get("is_deleted"):
            event.deleted.append(MessageDeleted(**about, external_id=message["mid"]))
            return
        quote = message.get("reply_to", {}).get("mid")
        for number, content in enumerate(_contents(message)):
            # Several photos at once have one id; ours must differ.
            external_id = message["mid"] + (f"#{number}" if number else "")
            add(external_id, reply_to_external_id=quote, **content)
    elif "postback" in item:
        press = item["postback"]
        external_id = press.get("mid") or f"postback.{person}.{at}"
        add(external_id, type="text", text=press.get("title") or press.get("payload"))
    elif "reaction" in item:
        reaction = item["reaction"]
        add(
            f"reaction.{reaction['mid']}.{person}.{at}",
            type="reaction",
            text=reaction.get("emoji") if reaction.get("action") != "unreact" else None,
            reply_to_external_id=reaction["mid"],
        )
    elif "delivery" in item or "read" in item:
        status, seen = ("read", item["read"]) if "read" in item else ("delivered", item["delivery"])
        mids = seen.get("mids") or ([seen["mid"]] if "mid" in seen else [])
        event.statuses += [StatusUpdate(**about, external_id=mid, status=status) for mid in mids]
        if not mids:
            event.statuses.append(
                StatusUpdate(
                    **about,
                    customer_external_id=person,
                    up_to=_milliseconds(seen["watermark"]),
                    status=status,
                )
            )
    else:
        event.unhandled = True


def _contents(message: Json) -> list[Json]:
    """What it shows, one per file. The text goes with the first."""
    found: list[Json] = []
    for attachment in message.get("attachments", []):
        payload = attachment.get("payload") or {}
        kind, url = attachment.get("type"), payload.get("url")
        if url and kind in _MEDIA:
            type, mime = _MEDIA[kind]
            type = "sticker" if payload.get("sticker_id") else type
            found.append({"type": type, "media": Media(ref=url, mime=mime)})
        elif url:  # a shared post, a reel, a story, a link
            title = payload.get("title") or attachment.get("title")
            found.append({"type": "text", "text": "\n".join(filter(None, (title, url)))})
        elif kind == "location" and "coordinates" in payload:
            at = payload["coordinates"]
            place = Location(latitude=at["lat"], longitude=at["long"])
            found.append({"type": "location", "location": place})
        else:
            found.append({"type": "unsupported"})
    text = message.get("text")
    if not found:
        return [{"type": "text", "text": text} if text else {"type": "unsupported"}]
    if text and found[0]["type"] == "text":
        # A link the customer typed is in the text and again as an attachment.
        shared = found[0]["text"].splitlines()[-1]
        found[0]["text"] = text if shared in text else f"{text}\n{found[0]['text']}"
    elif text:
        found[0]["text"] = text
    return found

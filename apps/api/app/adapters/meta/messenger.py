"""The Send API of Messenger, and of Instagram, which has almost the same."""

from typing import Any

from app.adapters.meta.client import MetaClient
from app.ports.channel import (
    Account,
    OutboundMessage,
    Recipient,
    RecipientInvalid,
    SendResult,
)


def _parts(account: Account, message: OutboundMessage) -> list[dict[str, Any]]:
    """One message holds a file or a text, never both."""
    if message.type not in ("text", "image", "document"):
        raise ValueError(f"{account.type} has no {message.type} messages")
    text = [{"text": message.text}] if message.text else []
    if not message.file:
        return text
    is_image = message.type == "image"
    file = {"type": "image" if is_image else "file", "payload": {"url": message.file.url}}
    # Instagram's documentation has another name for the same thing, for images only.
    name = "attachments" if is_image and account.type == "instagram" else "attachment"
    return [{name: file}, *text]


def _kind(account: Account, message: OutboundMessage) -> dict[str, str]:
    if message.human_agent:
        return {"messaging_type": "MESSAGE_TAG", "tag": "HUMAN_AGENT"}
    return {"messaging_type": "RESPONSE"} if account.type == "messenger" else {}


def messages_url(client: MetaClient, account: Account) -> str:
    base = client.instagram if account.type == "instagram" else client.facebook
    return base(f"{account.external_id}/messages")


async def send(
    client: MetaClient, account: Account, recipient: Recipient, message: OutboundMessage
) -> SendResult:
    if not recipient.external_id:
        raise RecipientInvalid("No user id")
    ids = []
    for part in _parts(account, message):
        body = {
            "recipient": {"id": recipient.external_id},
            **_kind(account, message),
            "message": part,
        }
        if message.reply_to_external_id and not ids:
            body["reply_to"] = {"mid": message.reply_to_external_id}
        try:
            answer = await client.send(messages_url(client, account), account.token, body)
        except Exception as exc:
            if ids:
                # The file arrived and its text didn't. "Try again" would send the file twice.
                raise RuntimeError("Only a part of the message was sent") from exc
            raise
        ids.append(answer["message_id"])
    return SendResult(ids[0], tuple(ids[1:]))


async def get_profile(client: MetaClient, account: Account, external_id: str) -> Recipient | None:
    if account.type == "instagram":
        url, fields = client.instagram(external_id), "name,username"
    else:
        url, fields = client.facebook(external_id), "first_name,last_name"
    found = await client.get(url, account.token, fields=fields)
    name = found.get("name") or " ".join(
        filter(None, (found.get("first_name"), found.get("last_name")))
    )
    return Recipient(external_id=external_id, name=name or None, username=found.get("username"))

"""WhatsApp Cloud API."""

from typing import Any

from app.adapters.meta.client import MetaClient
from app.ports.channel import Account, OutboundMessage, Recipient, RecipientInvalid, SendResult


def _to(recipient: Recipient) -> dict[str, str]:
    """Meta takes both and prefers the phone. The BSUID is all we have when it is hidden."""
    phone = recipient.wa_id or (recipient.phone or "").removeprefix("+")
    to = {"to": phone, "recipient": recipient.bsuid}
    found = {name: value for name, value in to.items() if value}
    if not found:
        raise RecipientInvalid("No phone number and no user id")
    return found


async def _content(client: MetaClient, account: Account, message: OutboundMessage) -> Any:
    if message.type == "text":
        return {"body": message.text, "preview_url": True}
    if message.type == "template":
        values = [{"type": "text", "text": value} for value in message.template.variables]
        return {
            "name": message.template.name,
            "language": {"code": message.template.language},
            "components": [{"type": "body", "parameters": values}] if values else [],
        }
    file = message.file
    uploaded = await client.post(
        client.facebook(f"{account.external_id}/media"),
        account.token,
        data={"messaging_product": "whatsapp", "type": file.mime},
        files={"file": (file.filename or "file", file.data, file.mime)},
    )
    content = {"id": uploaded["id"]}
    if message.text:
        content["caption"] = message.text
    if message.type == "document" and file.filename:
        content["filename"] = file.filename
    return content


async def send(
    client: MetaClient, account: Account, recipient: Recipient, message: OutboundMessage
) -> SendResult:
    body = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        **_to(recipient),
        "type": message.type,
        message.type: await _content(client, account, message),
    }
    if message.reply_to_external_id:
        body["context"] = {"message_id": message.reply_to_external_id}
    url = client.facebook(f"{account.external_id}/messages")
    answer = await client.send(url, account.token, body)
    return SendResult(answer["messages"][0]["id"])


async def mark_read(client: MetaClient, account: Account, external_message_id: str) -> None:
    await client.post(
        client.facebook(f"{account.external_id}/messages"),
        account.token,
        json={
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": external_message_id,
        },
    )


async def get_media(client: MetaClient, account: Account, media_id: str) -> tuple[bytes, str]:
    """Two steps: the id gives a link that works for 5 minutes, only with our token."""
    found = await client.get(client.facebook(media_id), account.token)
    data, _ = await client.download(found["url"], account.token)
    return data, found["mime_type"]

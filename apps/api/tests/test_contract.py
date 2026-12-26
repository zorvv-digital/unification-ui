"""Every call of docs/plan/screens-and-apis.md exists, and its answer has the fields shown."""

import re
from pathlib import Path

import pytest

from app.main import app

SCREENS_PAGE = Path(__file__).parents[3] / "docs/plan/screens-and-apis.md"
SPEC = app.openapi()
W = "/api/v1/workspaces/{wid}"
CHAT = f"{W}/conversations/{{conversation_id}}"

ME = """user.id user.name user.email user.email_verified user.is_platform_admin workspaces.id
    workspaces.name workspaces.role workspaces.status workspaces.timezone workspaces.permissions
    workspaces.last_used_at"""
MEMBER = "id name email role status last_active_at permissions assigned_chats"
INVITE = "id email status expires_at email_failed"
CONVERSATION = """id channel channel_status contact.id contact.name contact.phone
    last_message.text last_message.direction last_message.at unread waiting_since assigned_to.id
    assigned_to.name converted tags.id tags.name tags.color tags.ai reply.state reply.until
    ai.chat_switch ai.effective ai.reason ai.reason_text ai.failed ai.handover.reason
    ai.handover.reason_text ai.handover.message ai.handover.at"""
MESSAGE = """id conversation_id direction sender.type sender.id sender.name type text reply_to.id
    reply_to.text location.latitude location.longitude attachment.name attachment.mime
    attachment.size_bytes attachment.status
    attachment.url status error.code error.message client_id sent_at"""
QUICK_REPLY = "id title body"
CONTACT = """id channel name phone birthday agreed_to_offers tags.id tags.name tags.color tags.ai
    fields last_message_at conversation_id"""
TAG = "id name description color contact_count"
CONTACT_FIELD = "id label position contacts_with_value"
PRODUCT = "id name price_aed description category image_url enabled"
FILE = "id name mime size_bytes url created_at"
INSTRUCTION = "id name description body updated_at"
OFFER = """id title description discount_type discount_value valid_from valid_to policy all_products
    product_ids enabled status"""
CHANNEL = """id type display_name handle status lost_reason lost_at coexistence
    history_import_status quality_rating connected_by.id connected_by.name connected_at"""
AI_CONTROLS = """enabled platforms.whatsapp platforms.instagram platforms.messenger delay_min_s
    delay_max_s human_first_s hours_enabled hours.days hours.start hours.end away_text
    away_says_ai"""
PLAYGROUND_MESSAGE = """id role texts files.name files.mime files.url handover.reason
    handover.reason_text handover.message version.id version.number update.summary
    update.changed_sections update.version.number update.undo_version_id created_at"""
VERSION = "id number summary name saved current created_by.id created_by.name created_at"
ADMIN = """id name owner_email members.used members.limit ai_replies_this_month channels.connected
    channels.disconnected status"""


def in_list(fields: str) -> str:
    return " ".join(["next_cursor", *(f"items.{field}" for field in fields.split())])


def items(fields: str) -> str:
    return " ".join(f"items.{field}" for field in fields.split())


CALLS = [
    ("GET", "/api/v1/me", 200, ME),
    ("PUT", "/api/v1/me/current-workspace", 204, ""),
    ("POST", "/api/v1/workspaces", 201, "id name role"),
    ("PATCH", W, 200, "name timezone"),
    (
        "GET",
        f"{W}/members",
        200,
        " ".join(
            [f"members.{f}" for f in MEMBER.split()]
            + [f"invites.{f}" for f in INVITE.split()]
            + ["seats.used", "seats.limit"]
        ),
    ),
    ("GET", f"{W}/members/names", 200, "items.id items.name"),
    ("PATCH", f"{W}/members/{{member_id}}", 200, MEMBER),
    ("DELETE", f"{W}/members/{{member_id}}", 204, ""),
    ("POST", f"{W}/members/{{member_id}}/restore", 200, MEMBER),
    ("POST", f"{W}/invites", 201, INVITE),
    ("POST", f"{W}/invites/{{invite_id}}/resend", 200, INVITE),
    ("DELETE", f"{W}/invites/{{invite_id}}", 204, ""),
    ("GET", "/api/v1/invites/{token}", 200, "workspace_name email"),
    ("POST", "/api/v1/invites/{token}/accept", 200, "id name role"),
    ("GET", f"{W}/conversations", 200, in_list(CONVERSATION)),
    ("GET", CHAT, 200, CONVERSATION),
    ("GET", f"{CHAT}/messages", 200, in_list(MESSAGE)),
    ("POST", f"{CHAT}/read", 204, ""),
    ("POST", f"{CHAT}/messages", 202, MESSAGE),
    ("POST", f"{W}/messages/{{message_id}}/retry", 202, MESSAGE),
    ("POST", f"{CHAT}/notes", 201, MESSAGE),
    ("POST", f"{CHAT}/typing", 204, ""),
    ("POST", f"{W}/uploads", 201, "upload_id name mime size_bytes"),
    ("POST", f"{CHAT}/waiting/done", 200, CONVERSATION),
    ("PUT", f"{CHAT}/converted", 200, CONVERSATION),
    ("POST", f"{CHAT}/claim", 200, CONVERSATION),
    ("PUT", f"{CHAT}/assignee", 200, CONVERSATION),
    ("DELETE", f"{CHAT}/assignee", 200, CONVERSATION),
    ("PUT", f"{CHAT}/ai", 200, CONVERSATION),
    ("POST", f"{CHAT}/ai-draft", 200, "text"),
    ("POST", f"{CHAT}/handover/resolve", 200, CONVERSATION),
    ("GET", f"{W}/ai-controls", 200, AI_CONTROLS),
    ("PATCH", f"{W}/ai-controls", 200, AI_CONTROLS),
    ("PUT", f"{W}/ai-controls/platforms/{{platform}}", 200, AI_CONTROLS),
    ("GET", f"{W}/ai-failures", 200, "count"),
    ("POST", f"{W}/ai-failures/retry", 202, "count"),
    ("GET", f"{W}/playground/messages", 200, in_list(PLAYGROUND_MESSAGE)),
    ("POST", f"{W}/playground/messages", 200, PLAYGROUND_MESSAGE),
    ("DELETE", f"{W}/playground/messages", 204, ""),
    (
        "POST",
        f"{W}/playground/messages/{{reply_id}}/report",
        200,
        "summary changed_sections version.id version.number undo_version_id",
    ),
    ("GET", f"{W}/playground/versions", 200, in_list(VERSION)),
    ("POST", f"{W}/playground/versions/{{version_id}}/save", 200, VERSION),
    ("POST", f"{W}/playground/versions/{{version_id}}/revert", 200, VERSION),
    ("GET", f"{W}/channels", 200, items(CHANNEL)),
    (
        "GET",
        f"{W}/channels/meta/config",
        200,
        "app_id graph_version wa_config_id fb_login_config_id",
    ),
    ("POST", f"{W}/channels/whatsapp/connect", 201, CHANNEL),
    ("GET", f"{W}/channels/instagram/start", 200, "url"),
    (
        "POST",
        f"{W}/channels/messenger/pages",
        200,
        "session_id pages.id pages.name pages.picture_url pages.in_use",
    ),
    ("POST", f"{W}/channels/messenger/connect", 201, CHANNEL),
    ("DELETE", f"{W}/channels/{{channel_id}}", 204, ""),
    ("GET", f"{W}/quick-replies", 200, items(QUICK_REPLY)),
    ("POST", f"{W}/quick-replies", 201, QUICK_REPLY),
    ("PATCH", f"{W}/quick-replies/{{quick_reply_id}}", 200, QUICK_REPLY),
    ("DELETE", f"{W}/quick-replies/{{quick_reply_id}}", 204, ""),
    ("GET", f"{W}/contacts", 200, in_list(CONTACT)),
    ("GET", f"{W}/contacts/{{contact_id}}", 200, CONTACT),
    ("POST", f"{W}/contacts", 201, CONTACT),
    ("PATCH", f"{W}/contacts/{{contact_id}}", 200, CONTACT),
    ("DELETE", f"{W}/contacts/{{contact_id}}", 204, ""),
    ("GET", f"{W}/contacts/export.csv", 200, ""),
    ("POST", f"{W}/contacts/{{contact_id}}/tags", 200, CONTACT),
    ("DELETE", f"{W}/contacts/{{contact_id}}/tags/{{tag_id}}", 200, CONTACT),
    ("GET", f"{W}/tags", 200, f"used limit auto_tagging {items(TAG)}"),
    ("POST", f"{W}/tags", 201, TAG),
    ("PATCH", f"{W}/tags/{{tag_id}}", 200, TAG),
    ("DELETE", f"{W}/tags/{{tag_id}}", 204, ""),
    ("PATCH", f"{W}/settings/tagging", 200, "auto_tagging"),
    ("GET", f"{W}/contact-fields", 200, f"used limit {items(CONTACT_FIELD)}"),
    ("POST", f"{W}/contact-fields", 201, CONTACT_FIELD),
    ("PATCH", f"{W}/contact-fields/{{field_id}}", 200, CONTACT_FIELD),
    ("DELETE", f"{W}/contact-fields/{{field_id}}", 204, ""),
    ("GET", f"{W}/products", 200, in_list(PRODUCT)),
    ("POST", f"{W}/products", 201, PRODUCT),
    ("PATCH", f"{W}/products/{{product_id}}", 200, PRODUCT),
    ("DELETE", f"{W}/products/{{product_id}}", 204, ""),
    ("POST", f"{W}/products/{{product_id}}/image", 200, PRODUCT),
    ("GET", f"{W}/products/import-template.csv", 200, ""),
    ("POST", f"{W}/products/import", 202, "import_id"),
    (
        "GET",
        f"{W}/products/imports/{{import_id}}",
        200,
        "status created updated failed errors.row errors.reason",
    ),
    ("GET", f"{W}/files", 200, in_list(FILE)),
    ("POST", f"{W}/files", 201, FILE),
    ("PATCH", f"{W}/files/{{file_id}}", 200, FILE),
    ("DELETE", f"{W}/files/{{file_id}}", 204, ""),
    ("GET", f"{W}/instructions", 200, in_list(INSTRUCTION)),
    ("POST", f"{W}/instructions", 201, INSTRUCTION),
    ("PATCH", f"{W}/instructions/{{instruction_id}}", 200, INSTRUCTION),
    ("DELETE", f"{W}/instructions/{{instruction_id}}", 204, ""),
    ("GET", f"{W}/offers", 200, in_list(OFFER)),
    ("POST", f"{W}/offers", 201, OFFER),
    ("PATCH", f"{W}/offers/{{offer_id}}", 200, OFFER),
    ("DELETE", f"{W}/offers/{{offer_id}}", 204, ""),
    ("GET", "/api/v1/admin/workspaces", 200, in_list(ADMIN)),
    ("GET", "/api/v1/admin/workspaces/{workspace_id}/limits", 200, "members.used members.limit"),
    ("PUT", "/api/v1/admin/workspaces/{workspace_id}/limits", 200, "members.used members.limit"),
    ("POST", "/api/v1/admin/workspaces/{workspace_id}/block", 200, ADMIN),
    ("POST", "/api/v1/admin/workspaces/{workspace_id}/unblock", 200, ADMIN),
]


def fields_of(schema: dict, path: list[str]) -> bool:
    """Whether the answer has the field; looks through lists and "or null"."""
    if "$ref" in schema:
        schema = SPEC["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]
    for option in schema.get("anyOf", []):
        if fields_of(option, path):
            return True
    if schema.get("type") == "array":
        return fields_of(schema["items"], path)
    if not path:
        return True
    here = schema.get("properties", {}).get(path[0])
    return here is not None and fields_of(here, path[1:])


@pytest.mark.parametrize(
    ("method", "path", "status", "fields"), CALLS, ids=[f"{c[0]} {c[1]}" for c in CALLS]
)
def test_call_has_the_fields_of_its_screens(
    method: str, path: str, status: int, fields: str
) -> None:
    answer = SPEC["paths"][path][method.lower()]["responses"][str(status)]
    if not fields:
        return
    schema = answer["content"]["application/json"]["schema"]
    assert [f for f in fields.split() if not fields_of(schema, f.split("."))] == []


def test_no_call_is_missing_here() -> None:
    """A new call must be added to the list above, with its fields."""
    listed = {(method, path) for method, path, *_ in CALLS}
    real = {(m.upper(), path) for path, methods in SPEC["paths"].items() for m in methods}
    assert real - listed == {("GET", "/health"), ("GET", f"{W}/events")}


def test_filters_of_the_chat_list() -> None:
    parameters = SPEC["paths"][f"{W}/conversations"]["get"]["parameters"]
    names = {p["name"] for p in parameters if p["in"] == "query"}
    assert names == {
        *("channel", "assigned", "unread", "waiting", "handed_over", "ai", "tag_id", "wa_closed"),
        *("from", "to", "q", "cursor"),
    }


def test_every_call_on_the_screens_page_exists() -> None:
    def shape(path: str) -> str:
        return re.sub(r"\{[^}]*\}", "{}", path).rstrip("/")

    real = {f"{m.upper()} {shape(p)}" for p, methods in SPEC["paths"].items() for m in methods}
    missing = []
    for methods, path in re.findall(
        r"`((?:(?:GET|POST|PUT|PATCH|DELETE)(?:`?, `?)?)+) (/[^\s`?]+)", SCREENS_PAGE.read_text()
    ):
        for method in re.findall("[A-Z]+", methods):
            # "PATCH, DELETE /products" on that page means one product.
            candidates = [path, f"{path}/{{}}"]
            found = any(
                f"{method} {shape(prefix + candidate)}" in real
                for candidate in candidates
                for prefix in ("", "/api/v1", W)
            )
            if not found:
                missing.append(f"{method} {path}")
    assert missing == []

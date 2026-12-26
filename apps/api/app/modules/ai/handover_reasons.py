"""Why the AI asks for a person. How each one was chosen: docs/product/features/handover.md."""

from typing import Literal, get_args

HandoverReason = Literal[
    "ready_to_buy",
    "asked_for_person",
    "complaint",
    "needs_approval",
    "after_sale",
    "answer_not_found",
    "cannot_read_message",
    "sensitive_or_abusive",
    "other",
]

# For the AI, when it chooses one. The first that fits.
WHEN: dict[HandoverReason, str] = {
    "sensitive_or_abusive": "threats, insults, hate, someone in danger, health or legal trouble",
    "complaint": "angry or unhappy with the business, also when they want money back because of it",
    "asked_for_person": "wants a person, a manager or a call, and says nothing more",
    "ready_to_buy": "wants to order, pay, book or visit at a set time",
    "after_sale": "about something already bought: delivery status, change, return, repair, invoice",
    "needs_approval": "wants what only the team may decide: special price, reservation, big quantity",
    "answer_not_found": "a question about the business that you can't answer, and they want a person",
    "cannot_read_message": "sent something that you can't see or play, and it matters",
    "other": "a person is needed for another reason; say it in the message",
}

# For people: "This chat is handed over: ready to buy."
SHOWN: dict[HandoverReason, str] = {
    "ready_to_buy": "ready to buy",
    "asked_for_person": "asked for a person",
    "complaint": "complaint",
    "needs_approval": "needs approval",
    "after_sale": "question after buying",
    "answer_not_found": "answer not found",
    "cannot_read_message": "can't read the message",
    "sensitive_or_abusive": "sensitive or abusive",
    "other": "other",
}

REASONS: list[HandoverReason] = list(get_args(HandoverReason))

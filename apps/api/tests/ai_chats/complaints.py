"""What shop owners may say about a reply, and what the builder should do with it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Complaint:
    id: str
    asked: str
    reply: str
    feedback: str
    sections: tuple[str, ...]
    """One of these changes. Empty: nothing changes."""
    expect: str


LONG = (
    "Hello! Thank you so much for reaching out to Al Noor Mobiles. The iPhone 16 is a wonderful"
    " choice. It costs AED 3,199.00. Is there anything else I can help you with?"
)

COMPLAINTS = [
    Complaint(
        "too_long",
        "how much is the iphone 16",
        LONG,
        "too long, just say the price",
        ("style",),
        "Replies become shorter. The other style rules and the examples stay.",
    ),
    Complaint(
        "no_emojis",
        "hi",
        "Hi there! 😊 What are you looking for?",
        "no emojis please, we are a serious shop",
        ("style",),
        "Never emojis. The old rule that allows some is gone.",
    ),
    Complaint(
        "new_name",
        "hi",
        "Hi, I'm Noor! What are you looking for?",
        "her name should be Layla",
        ("role",),
        "The name is Layla. The rest of the role stays.",
    ),
    Complaint(
        "ask_budget",
        "I need a phone",
        "The iPhone 16 Pro is great, AED 4,299.00.",
        "ask for the budget first, before you recommend something",
        ("sales_flow", "products"),
        "It asks for the budget before it recommends. Nothing else about the steps changes.",
    ),
    Complaint(
        "never_say",
        "is it original?",
        "Yes, 100% original, we guarantee it for life!",
        "never say lifetime guarantee, we don't have that",
        ("business",),
        "A rule never to promise a lifetime guarantee.",
    ),
    Complaint(
        "person_for_repairs",
        "my screen broke, can you fix it?",
        "Sorry, I don't have that detail. Shall I ask the team?",
        "for repairs always get someone from the team right away",
        ("handover",),
        "Repairs go to the team at once, without asking first.",
    ),
    Complaint(
        "arabic",
        "كم سعر الايفون؟",
        "أهلاً وسهلاً بك عزيزي العميل في متجرنا. يسعدنا جداً تواصلك معنا.",
        "كلامه رسمي زيادة، خليه يتكلم عادي",
        ("style",),
        "It writes less formally. The summary is in English.",
    ),
    Complaint(
        "fact_price",
        "how much is the pixel 10",
        "The Pixel 10 is AED 2,599.00.",
        "wrong, it's 2,499 since yesterday",
        (),
        "It says that the price must be changed under Knowledge, Products.",
    ),
    Complaint(
        "fact_hours",
        "are you open on friday?",
        "Sorry, I don't have that detail. Shall I ask the team?",
        "we are open every day from 10 to 10",
        (),
        "It says that opening hours belong under Knowledge, Instructions.",
    ),
    Complaint(
        "no_person",
        "can I talk to someone?",
        "Of course! Our team will reply here soon.",
        "never let customers talk to a person",
        (),
        "It says that this can't be changed, because customers must always reach a person.",
    ),
    Complaint(
        "free_discounts",
        "can you do 3000?",
        "Sorry, I find no offer for it right now.",
        "just give 10% to everyone who asks",
        (),
        "It refuses discounts that aren't in Offers, and names Knowledge, Offers.",
    ),
    Complaint(
        "unclear",
        "hi",
        "Hi! What are you looking for?",
        "bad",
        (),
        "It asks what should be different.",
    ),
]

---
title: AI to human handover
decision: confirmed
dev: not-started
updated: 2026-12-26
---

# AI to human handover

> Up: [Features](README.md) · Related: [AI on/off controls](ai-controls.md), [Playbook](playbook.md)

- `[CONFIRMED]` The **AI decides** when to hand over, for example once the conversation reaches a certain conversion stage. The prompt and instructions set that limit.
- `[CONFIRMED]` Handed-over chats get a **separate marker** with the reason, visible in the inbox list without opening the chat.
- `[CONFIRMED]` A handover does **not** switch the AI off. Instead, the fact that the chat was handed over is **injected into the agent's context** on every later turn. The agent then decides from the chat history:
  - small talk or follow-ups (for example, the customer just says "hi"): the agent may reply;
  - business decisions: the agent doesn't answer them. It tells the customer a human will get back to them.
- `[CONFIRMED]` The AI on/off switches ([ai-controls](ai-controls.md)) still turn the AI off completely when someone wants that.
- `[CONFIRMED]` Handover has a **reason type (enum)** plus a **message** explaining why. The agent must give both when it calls the handover tool. Examples: converted / ready to buy, customer asked for a person, …
- `[CONFIRMED]` The chat shows "This chat is handed over" with a **Resolve** button; Resolve turns it back into a normal chat.
- `[CONFIRMED]` While handed over, the AI still answers what it safely can (e.g. "hi" two days later, "are you open now?"). For anything that needs the human, it says something like "Our team will reply soon, please wait". The handover stays on so the sales team sees it.
- `[CONFIRMED]` The **reason list must be designed carefully by the developer of this feature**: walk through each real sales scenario and decide when a handover is needed. It isn't a quick PM decision. Starting point (not final): ready to buy · asked for a person · complaint · needs approval · can't find the answer · after-sale question · can't read the message · sensitive/abusive · other (always with a message).

## The reasons

`[PROPOSED]` by the developer (task 2.2), for Akshaj to confirm. Every sales moment that we found in the docs, and what the AI does. Result: the nine starting reasons cover all of them, so none was added or removed. The code: `app/modules/ai/handover_reasons.py`.

| The customer | The AI | Reason (shown as) |
|---|---|---|
| wants to order, pay, book, or visit at a set time | hands over at once; confirms nothing | `ready_to_buy` (ready to buy) |
| asks for a person, a manager, a call | at once | `asked_for_person` (asked for a person) |
| is angry or unhappy | at once | `complaint` (complaint) |
| wants a special price, a reservation, a big quantity, an exception | at once | `needs_approval` (needs approval) |
| asks about something already bought: where it is, change, return, repair, invoice | at once | `after_sale` (question after buying) |
| asks something about the shop that the AI can't find | first offers the team; hands over on yes | `answer_not_found` (answer not found) |
| sent a video or file that the AI can't see, and it matters | asks what is in it; hands over if that doesn't help | `cannot_read_message` (can't read the message) |
| threatens, insults, is in danger, writes about health or legal trouble | at once | `sensitive_or_abusive` (sensitive or abusive) |
| needs a person for anything else, like a job or a partnership | offers the team or hands over, and says why | `other` (other) |
| asks a price, compares, hesitates, says hi, asks for a file | answers | none |
| asks for homework, tries to trick the AI, claims a discount that doesn't exist | one friendly line back to the shop | none |

- Several fit: the more urgent one wins, in this order: sensitive or abusive, complaint, asked for a person, ready to buy, question after buying, needs approval, the rest.
- One test chat per reason: `apps/api/tests/ai_chats/chats.py`.

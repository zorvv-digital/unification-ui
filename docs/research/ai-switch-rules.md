---
title: AI switch rules (analysis)
decision: proposed
updated: 2026-12-23
---

# AI switch rules (analysis)

> Up: [Research](README.md) · Related: [AI on/off controls](../product/features/ai-controls.md), [Handover](../product/features/handover.md), [Roles: chat ownership](../product/roles.md#chat-ownership-avoids-conflicts), [Unified inbox](../product/features/unified-inbox.md), [UX messages](../product/ux-messages.md)

Everything here is `[PROPOSED]` unless marked `[CONFIRMED]` (copied from the feature docs). Source ideas: `openspec/changes/ai-agent-runtime/design.md` (raw draft).

## 0. Confirmed inputs

| Fact | Source |
|---|---|
| `[CONFIRMED]` 3 switches: account (admin), platform (admin), chat (assignee or admin) | ai-controls |
| `[CONFIRMED]` Unassigned chat: claim it before changing its AI | roles |
| `[CONFIRMED]` Active hours: AI replies only inside the business's windows | ai-controls |
| `[CONFIRMED]` Controls in Settings → AI controls and in the chat header | ai-controls |
| `[CONFIRMED]` Handover does NOT switch AI off; it is injected into context; switches still turn AI fully off | handover |
| `[CONFIRMED]` Removing a member: their chats become unassigned | team |
| `[CONFIRMED]` Platform admin can block a business; code checks allowances, not plan names | platform-admin, 0004 |
| `[CONFIRMED]` Every action shows a clear, specific message | ux-messages |
| `[CONFIRMED]` No Publish step in the playground; changes apply directly | playground |

## 1. Precedence rule (one formula)

`[PROPOSED]`

```
AI replies to customer message M in chat C  =
      business NOT blocked
  AND channel of C connected
  AND agent ready            (a prompt is saved)
  AND allowance left         (plans-and-usage "ai_reply")
  AND account switch ON
  AND platform switch(C.platform) ON
  AND chat switch(C) ON
  AND (active hours disabled OR now inside a window)
  AND channel can send free text   (WhatsApp 24 h window open)
  AND M is the newest customer message in C
  AND no human message in C after M
  AND M arrived while every gate above was open   (no late replies)
```

Principles:

| # | Principle |
|---|---|
| P1 | Pure AND. Any OFF wins. No switch can force the AI ON over another. |
| P2 | Each switch stores **its own value only**. Changing a higher level never writes to lower levels (no cascade). |
| P3 | Gates are checked when the AI decides to reply, and the **explicit gates** (blocked, switches, human replied) again right before sending. |
| P4 | Turning anything ON never answers old messages. The AI answers from the **next** customer message. |
| P5 | Handover is **not a gate** `[CONFIRMED]`: it only changes what the AI may say. |
| P6 | The chat switch belongs to the **chat**, not the person. It survives claim, reassign and member removal. |
| P7 | Every switch change is logged (who, when, old → new, reason) and shown as a team-only line in the chat. |

Defaults:

| Switch | Default |
|---|---|
| Account | OFF at signup; admin turns it ON after testing in the playground (see Q1) |
| Platform | ON when a channel is first connected; keeps its value across disconnect/reconnect |
| Chat | ON for every new chat |
| Active hours | Disabled (AI any time) until the admin enables it |

## 2. Gate order and reason codes

First failing gate = the reason shown. Order = display priority.

| # | Gate | Reason code | Scope |
|---|---|---|---|
| 1 | Business blocked | `business_blocked` | all chats |
| 2 | Channel disconnected | `channel_disconnected` | platform |
| 3 | Agent has no prompt | `agent_not_ready` | all chats |
| 4 | Allowance used up | `allowance_exceeded` | all chats |
| 5 | Account switch OFF | `account_off` | all chats |
| 6 | Platform switch OFF | `platform_off` | platform |
| 7 | Chat switch OFF (manual) | `chat_off` | chat |
| 7b | Chat switch OFF by human reply (if Q4 = yes) | `chat_paused_human_replied` | chat |
| 8 | Outside active hours | `outside_active_hours` | all chats |
| 9 | WhatsApp 24 h window closed | `window_closed` | chat |
| — | Message superseded / human replied after it | `superseded` / `human_replied` | single message |
| — | LLM failed after retries | `llm_failed` | single message |

## 3. Decision table

`Y` = open, `N` = closed, `-` = any. Rows are evaluated top-down; first match wins.

| Blocked | Connected | Agent ready | Allowance | Account | Platform | Chat | In hours | WA window | Handover open | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| Y | - | - | - | - | - | - | - | - | - | No reply · `business_blocked` |
| N | N | - | - | - | - | - | - | - | - | No reply (no messages arrive) · `channel_disconnected` |
| N | Y | N | - | - | - | - | - | - | - | No reply · `agent_not_ready` |
| N | Y | Y | N | - | - | - | - | - | - | No reply · `allowance_exceeded` |
| N | Y | Y | Y | OFF | - | - | - | - | - | No reply · `account_off` |
| N | Y | Y | Y | ON | OFF | - | - | - | - | No reply · `platform_off` |
| N | Y | Y | Y | ON | ON | OFF | - | - | - | No reply · `chat_off` |
| N | Y | Y | Y | ON | ON | ON | N | - | - | No reply · `outside_active_hours` |
| N | Y | Y | Y | ON | ON | ON | Y | N | - | No reply · `window_closed` |
| N | Y | Y | Y | ON | ON | ON | Y | Y | N | **AI replies normally** |
| N | Y | Y | Y | ON | ON | ON | Y | Y | Y | **AI replies in handover mode** `[CONFIRMED]`: small talk only; business questions → "a team member will get back to you" |

Separate from the table: a human reply in the chat always cancels a pending AI reply to earlier messages (no double answer), whatever Q4 decides.

## 4. Conflicts and edge cases

| # | Case | Rule `[PROPOSED]` |
|---|---|---|
| E1 | Admin turns account OFF, later ON. Chats the assignee had switched OFF | Stay OFF (P2). Only that chat's switch turns them ON. |
| E2 | Admin turns account ON: does it reset chats / platforms? | No. Settings confirm text: "AI is on. Chats and platforms that are switched off stay off." |
| E3 | Admin turns platform OFF then ON | Same as E1: chat values untouched. |
| E4 | Admin switches a chat that is assigned to someone | Allowed `[CONFIRMED]`. Assignee sees a team line + toast "Admin turned AI off in this chat". Assignee can switch it back (no admin lock in v1, see Q8). |
| E5 | Two people switch the same chat at once (assignee + admin) | Request sends the **target value** ("set OFF"), not "toggle", so repeats are harmless. Last write wins. Both screens update live; the other person gets a toast "Ahmed turned AI on just now". |
| E6 | Unassigned chat | AI follows its chat switch (default ON). Toggle disabled: "Claim this chat to change AI". Admin can switch it without claiming (docs only say "claim first"; see Q13). |
| E7 | Chat claimed | Switch value unchanged. |
| E8 | Chat reassigned | Switch value unchanged (P6). Assignment notification states it: "Assigned to you · AI is off in this chat". |
| E9 | Assignee removed | Chats become unassigned `[CONFIRMED]`; switch values unchanged. Confirm dialog adds: "3 of these chats have AI off. They will get no reply until someone claims them." (see Q6) |
| E10 | Removed member restored | Permissions return, chats don't `[CONFIRMED]`; switches untouched. |
| E11 | Message arrives while account OFF, then account turned ON | No late reply (P4). AI answers from the customer's next message. The waiting badge already shows the chat to sales. (see Q2) |
| E12 | Same for chat / platform turned ON, allowance restored, business unblocked, channel reconnected, agent prompt saved | Same as E11: no backlog replies. |
| E13 | Customer mid-conversation when active hours end (AI was replying, now outside) | Hard cut: the next customer message gets no AI reply. No grace period in v1 (see Q3). Team line in chat: "Active hours ended · AI stopped replying". |
| E14 | Active hours end while the AI is generating a reply | Hours are checked at decision time only; a reply already being generated is sent. Explicit switches are re-checked before send (E15). |
| E15 | Any switch turned OFF while the AI is generating | Re-check before send; if OFF → discard, log `switched_off_during_run`. |
| E16 | Human replies while the AI is generating | Discard the AI reply (no double answer). |
| E17 | Message arrives just before a window starts/ends (8 s debounce crosses the boundary) | Decision time counts, not arrival time. |
| E18 | Active hours enabled with zero windows | Block save: "Add at least one time window, or turn active hours off." |
| E19 | Overnight window (22:00–06:00) | Allowed; shown "22:00 → 06:00 next day". Business timezone. |
| E20 | Timezone changed | Windows reinterpreted in the new timezone immediately. |
| E21 | Handover + AI ON | Handover mode `[CONFIRMED]`. Handover stays open until a person clicks Resolve. |
| E22 | Handover + human manual reply | If Q4 = yes: chat pauses (`chat_paused_human_replied`); handover stays open. If someone turns the chat back ON while the handover is open, warn: "Handover still open. AI will only make small talk until you resolve it." |
| E23 | Handover resolved | AI back to normal mode **only if** the chat switch is ON. Resolve does not turn the chat ON. |
| E24 | Manual reply (Q4 = yes) in a chat whose AI is already OFF | No change. |
| E25 | Manual reply (Q4 = yes) by someone who is not the assignee, or in an unassigned chat | Still pauses (system effect, not a user toggle). Team line names who replied. Turning it back ON still needs assignee/admin/claim (see Q5). |
| E26 | What counts as a "manual reply" (Q4 = yes) | Counts: typed message, quick reply, file sent by a person. Doesn't count: team-only notes, campaign messages, "mark done", "mark converted", tags. |
| E27 | Reply sent from the native WhatsApp Business / IG app (outside our app) | Treat as a manual reply if Meta delivers it as an echo; depends on the Meta integration (verify). |
| E28 | Allowance runs out | AI stops in all chats at the next decision; a reply already being generated is sent. Admin banner. Warn admin at 80 % (see Q9). |
| E29 | Business blocked | All AI stops; switches keep their values; unblock resumes from the next message. |
| E30 | Channel disconnected | No messages in or out; platform switch keeps its value; reconnect resumes from the next message. |
| E31 | Agent has no prompt yet (new business) | AI never replies. Settings → AI controls: account switch can't be turned ON: "Set up your agent in the Playground first." |
| E32 | LLM fails (after retries) | No customer message. Team-only line: "AI couldn't reply (AI provider error). Please reply manually." Chat stays AI ON; waiting badge keeps counting. 3 failures in 10 min across the business → admin banner. |
| E33 | WhatsApp 24 h window closed | AI can't send free text and never sends templates. Header: "AI can't reply: WhatsApp 24-hour window closed." |
| E34 | Waiting badge vs AI | An AI reply counts as "our reply" and clears the waiting badge. A skipped AI reply doesn't. |
| E35 | Playground | Ignores account/platform/chat switches and active hours (so the admin can test with the account OFF). Blocked business can't use it. Allowance: see Q10. |
| E36 | Salesperson without R2 (can't reply manually) claims a chat and turns AI OFF | Dead chat risk. Claiming requires R2 (see Q7). |
| E37 | Several numbers/pages on one platform | Platform switch covers all of them `[CONFIRMED: switch is per platform]`. |
| E38 | Settings and chat header show different things | Both read one computed `ai_state(chat)` = `{effective, reason, chat_value, handover_open}`; never computed separately in the UI. |

## 5. UI per state

Chat header = toggle for the chat's own value + a status line for the effective state. Inbox list = small AI icon + reason on hover. Settings = account/platform switches + active hours.

| Effective state | Chat header status line | Chat toggle | Inbox list icon |
|---|---|---|---|
| Replying | "AI is replying in this chat" | ON, enabled (assignee/admin) | AI on |
| Handover mode | "Handed over · {reason}. AI only makes small talk until resolved." + **Resolve** | ON, enabled | Handover marker + reason `[CONFIRMED]` |
| `chat_off` | "AI is off in this chat · turned off by {name}, {time}" | OFF, enabled | AI off |
| `chat_paused_human_replied` | "AI paused because {name} replied · turn on to let AI reply again" | OFF, enabled | AI off |
| `outside_active_hours` | "AI is outside active hours · back at {next start}" | Own value, enabled | AI sleeping |
| `account_off` | "AI is off for the whole account" (+ admin: "Turn on in Settings → AI controls") | Own value, enabled, greyed; label "Your setting: On (not active)" | AI off |
| `platform_off` | "AI is off for all {WhatsApp} chats" (+ admin link) | as above | AI off |
| `allowance_exceeded` | "AI reply allowance used up. AI is paused in all chats." (+ admin: "See plan") | as above | AI off |
| `agent_not_ready` | "AI agent isn't set up yet" (+ admin: "Open Playground") | as above | AI off |
| `business_blocked` | "This business is blocked. Contact support." | disabled | — |
| `channel_disconnected` | "{Instagram} is disconnected. Reconnect in Settings → Channels." | disabled | — |
| `window_closed` | "AI can't reply: WhatsApp 24-hour window closed" | Own value, enabled | AI off |
| Unassigned chat (any state) | status line as above | disabled, tooltip "Claim this chat to change AI" (admin: enabled) | — |
| Non-assignee viewer | status line as above | disabled, tooltip "Only {assignee} or an admin can change AI here" | — |

Toasts / confirms:

| Action | Message |
|---|---|
| Chat ON | "AI is on in this chat. It will reply to the customer's next message." |
| Chat ON while a higher level is OFF | "Saved. AI won't reply yet: AI is off for the whole account." |
| Chat ON while handover open | "Handover still open. AI will only make small talk until you resolve it." |
| Chat OFF | "AI is off in this chat. Only your team will reply." |
| Account OFF (confirm) | "Turn off AI for all chats? Customers will get no AI replies until you turn it back on." |
| Account ON | "AI is on. Chats and platforms that are switched off stay off. AI replies to new messages only." |
| Platform OFF (confirm) | "Turn off AI for all {N} WhatsApp chats?" |
| Someone else changed it | "{name} turned AI {on/off} in this chat just now." |
| Team-only chat line (every change) | "AI turned {on/off} by {name} · {time}" / "AI paused: {name} replied" / "Active hours ended · AI stopped replying" |

## 6. Questions for the PM

| # | Feature | Question | Recommendation |
|---|---|---|---|
| Q1 | AI controls | Account switch default at signup: OFF or ON? | OFF; admin turns it on after testing. |
| Q2 | AI controls | When AI is turned back ON, answer the customer's last unanswered message? | No; only the next message (no late replies). |
| Q3 | AI controls | Grace period when active hours end mid-conversation? | No grace in v1; hard cut. |
| Q4 | AI controls | Manual human reply auto-pauses AI in that chat (pending D6)? | Yes. |
| Q5 | AI controls | If Q4 = yes: does a reply by a non-assignee also pause? | Yes; it's a system effect, logged with the name. |
| Q6 | Team | Member removed: chats that have AI OFF — keep OFF or turn ON? | Keep OFF; the confirm dialog warns with the count. |
| Q7 | Roles | Does claiming a chat require R2 (reply manually)? | Yes, to avoid AI-off chats nobody can answer. |
| Q8 | AI controls | Can the admin lock a chat so the assignee can't switch it back? | No lock in v1. |
| Q9 | AI controls | Warn the admin before the AI allowance runs out? | Yes, at 80 % and at 100 %. |
| Q10 | Playground | Do playground replies count against the AI allowance? | No (or a separate small limit). |
| Q11 | AI controls | Chat toggle when a higher level is OFF: editable (preset) or locked? | Editable, labelled "Your setting: On (not active)". |
| Q12 | AI controls | Per-chat "ignore active hours" override? | No in v1. |
| Q13 | Roles | Can the admin switch an unassigned chat's AI without claiming it? | Yes. |

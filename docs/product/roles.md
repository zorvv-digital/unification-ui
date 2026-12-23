---
title: Roles
decision: confirmed
updated: 2026-12-24
---

# Roles

> Up: [Product](README.md) · Related: [AI on/off controls](features/ai-controls.md), [Unified inbox](features/unified-inbox.md), [0005](../decisions/0005-roles-and-permissions.md)

- `[CONFIRMED]` **Owner/Admin** manages everything and creates the sales accounts.
- `[CONFIRMED]` The **sales team** sees chats and follows up manually.
- `[CONFIRMED]` This is a SaaS, so we ship **one generic set of rules**, and each admin switches them on or off for each salesperson.

## Chat ownership (avoids conflicts)

- `[CONFIRMED]` There are thousands of chats, so we **don't** control which chats each person can see. That would need manual assignment of every chat, which doesn't work at that scale.
- `[CONFIRMED]` Instead, a chat can be **assigned to one person**: "I'll handle this one" or "he'll handle this one".
- `[CONFIRMED]` For an assigned chat, only the **assigned person and the admin** can turn AI on or off. This stops two people flipping the same switch.
- `[CONFIRMED]` For an unassigned chat, you must **claim it first** before you can turn its AI on or off.

## Generic rule set (admin toggles per salesperson)

| # | Rule | Default | Decision |
|---|---|---|---|
| R1 | See chats from **before** this salesperson's account was created (off = only new chats from then on) | on | `[CONFIRMED]` |
| R2 | Reply to customers manually | on | `[CONFIRMED]` |
| R3 | Assign a chat to someone else | off | `[CONFIRMED]` |
| R4 | See customer phone numbers | on | `[CONFIRMED]` |
| R5 | Export contacts | off | `[CONFIRMED]` |
| R6 | Create and send campaigns | off | `[CONFIRMED]` |
| R7 | Edit agents, playbook and instructions (playground) | off | `[CONFIRMED]` |
| R8 | Upload files to the files library | off | `[CONFIRMED]` |
| R9 | Connect or disconnect channels | off | `[CONFIRMED]` |
| R10 | View dashboard (Overview page) | off | `[CONFIRMED]` |

`[CONFIRMED]` No rules that hide new leads from some salespeople. Too complex.

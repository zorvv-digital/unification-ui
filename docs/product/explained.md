---
title: The product explained
decision: mixed
updated: 2026-12-25
---

# The product explained

> Up: [Product](README.md) · Related: [Glossary](glossary.md), [Roles](roles.md), [Screens and their APIs](../plan/screens-and-apis.md)

For anyone who knows nothing about this project yet: a teammate or an AI agent. Read it once (10 minutes) before your first task. It explains; the exact rules are in the linked pages, and they win if something differs. The people and shops here are made up.

## In one minute

Shops in the UAE get customer messages on WhatsApp, Instagram and Messenger: three apps, often on one phone. Messages are forgotten and customers buy somewhere else.

We build **one web app** where a shop sees all these chats in one list. The whole sales team answers from there. An **AI salesperson** can answer too, using only what the shop has told it, and calls a person when one is needed.

Many shops use the same app. Each shop sees **only its own** data. This is the most important rule in the whole product.

## One customer, from start to end

*Al Noor Mobiles* sells phones in Dubai. **Omar** owns it. **Mariam** is a salesperson. **Sara** is a customer.

1. Omar **signs up** and types the shop's name. He is now the shop's admin.
2. He **connects** the shop's WhatsApp number and Instagram account.
3. He **invites** Mariam by email. She joins with her Google account. Omar chooses what she may do.
4. He adds the shop's **products**, a price list **file**, an **instruction** ("If they ask about paying monthly, send emi.pdf") and an **offer** (10% off until Friday).
5. Sara writes on Instagram: "Is the blue one available?" She becomes a **contact** by herself, and her chat appears in the **inbox** at once.
6. The **AI** answers like a salesperson, with the real price from the product list. It confirms the 10% because that offer exists. It would never invent one.
7. Sara writes: "I want 3, today." The AI can't confirm orders, so it **hands the chat over** with the reason "ready to buy". Mariam gets an **alert** on her phone.
8. Mariam **claims** the chat ("this one is mine"), answers, sells, and presses **Mark as converted**.
9. Sara's contact gets the **tag** "Phones". Next month Omar sends a **campaign** on WhatsApp to everyone with that tag who agreed to receive offers.
10. Omar opens the **overview** and sees how many new customers, sales and handovers there were.

## Which feature does what

**M** = the milestone it is built in. Milestones 3 and 4 aren't final yet. Milestone 1 uses **test messages**: nothing is connected to the real WhatsApp, Instagram or Messenger.

| Feature | In simple words | Who uses it | Easy to get wrong | M | Spec |
|---|---|---|---|---|---|
| **Foundation** | The empty house: backend, web app, database, background jobs, live updates, tests | developers | One backend program does everything; no second server | 1 | [setup-foundation](../../openspec/changes/setup-foundation/proposal.md) |
| **Signup, login, team** | Who you are, which shop you are in, what you may do there | everyone; the admin manages | One person can be in several shops with different permissions in each. Removing a person can be undone | 1 | [identity-and-access](../../openspec/changes/identity-and-access/proposal.md) |
| **Plans and limits** | Stops misuse: 20 people, 5,000 products and so on | works in the background | Nobody pays inside the app yet. A limit can differ per shop, so never write "20" in the code | 1 | [plans-and-usage](../../openspec/changes/plans-and-usage/proposal.md) |
| **Contacts** | The list of customers and what we know about them | whole team | Sara on WhatsApp and Sara on Instagram are **two** contacts, on purpose. "Delete" only hides | 1 | [contacts](../../openspec/changes/contacts/proposal.md) |
| **Inbox** | All chats in one place; the main screen of the product | whole team, all day | After 24 hours without a message from the customer, Meta limits who can reply and how (below) | 1 | [unified-inbox](../../openspec/changes/unified-inbox/proposal.md) |
| **Knowledge** | What the shop tells the AI: products, files, instructions, offers | admin, and people who are allowed | The spec's name is "agent-connectors". In milestone 1 only the lists are built; the AI reads them later | 1 | [agent-connectors](../../openspec/changes/agent-connectors/proposal.md) |
| **Our admin panel** | We (Verde and Zorvv) see all shops, change limits, block a shop | only us | Not the shop's admin. It never shows customer chats | 1 | [platform-admin](../../openspec/changes/platform-admin/proposal.md) |
| **Connecting channels** | The shop links its WhatsApp, Instagram and Messenger | admin | The shop keeps using WhatsApp on its phone with the same number | 2 | [meta-channel-connection](../../openspec/changes/meta-channel-connection/proposal.md) |
| **AI salesperson** | Answers customers, hands over to a person | customers talk to it; the team watches | Off for a new shop. When it doesn't answer, the chat always says why | 3 | [ai-agent-runtime](../../openspec/changes/ai-agent-runtime/proposal.md) |
| **Playground** | The shop chats with its own AI and tells it what to do better | admin | A second AI, the "builder", changes the first one's instructions | 3 | [playground](../../openspec/changes/playground/proposal.md) |
| **Tags** | What the customer wants to buy: "Phones", "iPhone 16" | whole team, and the AI | Not a sales stage like "interested" | 3 | [tagging](../../openspec/changes/tagging/proposal.md) |
| **Campaigns** | One WhatsApp message to many customers; a birthday offer | admin, and people who are allowed | WhatsApp only. Meta must approve the text first. Only to people who agreed | 4 | [campaigns](../../openspec/changes/campaigns/proposal.md) |
| **Alerts** | A message on the phone when a person is needed | whole team | Only four kinds, so nobody starts ignoring them | not set | [platform-ops](../../openspec/changes/platform-ops/proposal.md) |
| **Overview** | A few numbers: new customers, sales, AI answers, handovers | admin, and people who are allowed | No charts. The spec's folder has an old name | not set | [multi-business-overview](../../openspec/changes/multi-business-overview/proposal.md) |

## The rule behind many screens: 24 hours

Meta owns WhatsApp, Instagram and Messenger, and decides when a shop may write. The clock starts at the **customer's last message**; every new message from the customer starts it again.

| Time since the customer wrote | WhatsApp | Instagram, Messenger |
|---|---|---|
| Up to 24 hours | write freely | write freely |
| 24 hours to 7 days | only a text Meta approved before | a person can write, the AI can't |
| After 7 days | only a text Meta approved before | wait until the customer writes |

If we break this, Meta limits the shop's account. So the backend checks it, not only the screen.

## Words that are easy to mix up

| Word | Means here | Not |
|---|---|---|
| Business, workspace, shop | the same thing: one customer of ours. "Workspace" in code, "business" on screens | |
| Customer | a person who writes to the shop | the shop itself |
| Contact / chat | the person / the messages with that person | |
| Admin, owner | the person who runs one shop | us (that is "platform admin") |
| Claim / assign | I take the chat / I give it to someone | hiding it from the others: everyone still sees it |
| Handover | the AI asks for a person | switching the AI off |
| Mark done | hides the "Waiting 12 min" badge | closing the chat |
| Instruction | a note the shop writes for the AI | our prompt |

More words: [glossary](glossary.md).

## How the parts work together

```
Customer's phone → Meta → our backend → database
                              ├→ background job: save the message, later: ask the AI
                              └→ live update → web app shows the message without a refresh
Salesperson → web app → our backend → background job → Meta → customer's phone
```

In milestone 1 a **test command** takes Meta's place.

| Part | Job |
|---|---|
| **Web app** (`apps/web`) | What people see. Asks the backend for data. Decides nothing important by itself |
| **Backend** (`apps/api`) | Checks who you are and what you may do, applies the rules, saves the data |
| **Background job** | Work that shouldn't make a person wait, like sending a message |
| **Live update** | A small note from the backend, "this chat changed"; the web app then loads it again |

## Doing one task

1. **What is it?** Read the feature's row above.
2. **Why, and what is not included?** `proposal.md` in the spec folder (one page).
3. **What must happen?** `specs/`: each "Scenario" is one situation and its expected result. Each becomes a test.
4. **What does the screen need, what does the API give?** [Screens and their APIs](../plan/screens-and-apis.md), then the feature's `design.md`.
5. **Your task:** its line in `tasks.md`: what, hours, what must be finished first, which tests to write first.
6. **Say it back.** Before you build, write in your own words: who uses this, what they want to do, what can go wrong. If you can't, ask the PM first.
7. Build it, run all tests, try it like Mariam or Omar would.
8. Something isn't written anywhere? Don't guess. Ask the PM.

**Designing a screen?** The look is yours, inspired by [our old demo](../plan/screens-and-apis.md#look-and-feel). Fixed are: which information is shown, what can be done, the texts, and that it works on a phone. Always design these too: loading, empty, error, and "you aren't allowed to do this".

**Using an AI assistant?** Start with:

> Read `AGENTS.md`, `docs/product/explained.md`, `docs/plan/screens-and-apis.md`, and the folder `openspec/changes/<feature>/`. I'm doing task `<number>`. First explain to me in simple words what it is, who uses it, and how it connects to the other features. Don't write code until I say yes.

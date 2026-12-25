---
title: "Team: start here"
decision: mixed
updated: 2026-12-25
---

# Team: start here

> Up: [Plan](README.md) · Related: [The product explained](../product/explained.md), [Screens and their APIs](screens-and-apis.md), [Accounts and keys](../process/accounts-and-keys.md), [Milestone 1 build plan](milestone-1.md)

You don't need to know anything about the project yet.

## Who does what in milestone 1

`[CONFIRMED]` (PM, 2026-12-25)

| Who | Work | Hours |
|---|---|---|
| **Duet** (Claude's cloud agent) | Backend, APIs, and the code that connects screens to them | |
| **Akshaj** | The shared style, then the inbox screens. Checks that everyone's screens match | 31 |
| **Libin** | Contacts, knowledge (products, files, instructions, offers) and admin panel screens | 34 |
| **Ahmed** | Accounts and keys, then signup, login, team and settings screens, and limit messages | 22 |
| **Ashwin** | Decisions, looks at the designs | |

Hours are estimates for building, without design time and testing by hand.

## Your first day

1. Read [The product explained](../product/explained.md) (10 minutes).
2. Get the project: `git clone https://github.com/zorvv-digital/unification-ui.git`. Install Git, Docker Desktop and Node 24.
3. Open [tasks.xlsx](tasks.xlsx), sheet "Tasks". Filter **Owner** = your name. Those are your tasks. Column "Milestone" shows which come now.
4. Run the old demo and click through it: [how](screens-and-apis.md#look-and-feel).
5. Read your screens in [Screens and their APIs](screens-and-apis.md): what each one shows and what each button does.
6. Start with the row below.

| Who | Start now | Wait for |
|---|---|---|
| Akshaj | Design the shared style from the demo: colours, text sizes, buttons, form fields, menu, table, pop-up, and the loading, empty and error looks. Show the PM. Then design the inbox | Building: the web project from Duet |
| Libin | Design the contacts page, then knowledge, then the admin panel. Use Akshaj's style when it's there | Building: the API contract from Duet, the style from Akshaj |
| Ahmed | Create the accounts: [step by step](../process/accounts-and-keys.md). Then design login, signup and the team page | Building: the API contract from Duet, the style from Akshaj |

**"API contract"** = Duet has made every address the screens need, with example data. The PM tells you when it's ready. From then on you can build everything; the example data turns into real data later, without changing your screen.

## Doing a task

**What to do in your task, step by step:** [Team tasks](team-tasks.md). The sheet links to the right card in the column "How to do it".

General steps, and a ready prompt for your AI assistant: [Doing one task](../product/explained.md#doing-one-task).

## Git, step by step

`[PROPOSED]`

1. Get the newest version: `git checkout main`, then `git pull`.
2. Make your own branch, one per screen: `git checkout -b feat/contacts-screen`.
3. Work. Save often in small steps: `git add <files>`, then `git commit -m "feat(contacts): add the contacts table"`.
4. Send it: `git push -u origin feat/contacts-screen`.
5. On GitHub, open a **pull request** into `main`. Say which task it is and add screenshots, one from a computer and one from a phone.
6. One teammate looks at it. The automatic checks must be green. Then merge.

- Never push straight to `main`. Never use force-push.
- You work in the screens. Don't change `apps/api` or `apps/web/src/lib`: that's Duet's part. Something missing there? Write it in [open questions](../open-questions.md) and tell the PM.
- Shared pieces (buttons, colours, menu) are changed only by Akshaj. Need something new? Ask Akshaj.
- Don't use the old branches (`dev`, `feature/add-…`). They're from an earlier version.
- Never commit `.env` files or keys.
- "Conflict" and not sure? Stop and ask. Don't delete someone's work.

## Doubts you may have

| Doubt | Answer |
|---|---|
| I got a key. Who gets it? | [I have a key. Now what?](../process/accounts-and-keys.md#i-have-a-key-now-what) |
| Can I change what a screen shows? | No, ask the PM. How it looks is up to you |
| Which text do I write on the screen? | The exact texts are in the feature's `design.md`, "Screens and states" |
| The API doesn't give what I need | Don't invent it. Open questions + tell the PM |
| The spec is unclear | Ask the PM. Don't guess |
| I'm finished. What now? | Change "Status" in the sheet to "In review", ask a teammate to look, take your next task |
| Where is the backend? | Not there yet: Duet builds it |

**A doubt while working? In this order:**

1. [Answers to likely questions](screens-and-apis.md#answers-to-likely-questions).
2. Ask your AI assistant, with this:
   > I'm doing task `<number>`. My doubt: `<doubt>`. Look for the answer in `docs/` and `openspec/changes/<feature>/`. Quote the line and the file. If it isn't written there, say "not written" and don't guess.
3. "Not written"? Ask the PM in one message: which screen, what is unclear, and what you would do. Go on with another part meanwhile.
4. The answer goes into the docs, so nobody asks it twice.

AI assistants often raise doubts about things that are already decided or belong to a later milestone. Step 2 filters those out.

Every day, send the PM a short update: done, next, stuck.

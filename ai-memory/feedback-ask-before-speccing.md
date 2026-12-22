---
name: feedback-ask-before-speccing
description: "User owns every decision; since 2026-12-21 fast process: draft whole-feature specs with PROPOSED defaults, user reviews one short table per feature"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2d2d3dda-4d5f-4665-b3cd-1e2c01c03bc5
  modified: 2026-12-17T10:41:25.419Z
---

Don't start writing an OpenSpec change, spec or scope on my own initiative. First list the decisions it needs, one short line each with options and my recommendation. Write the spec only after the user decides and says go. Every decision is the user's, however small (libraries, defaults, endpoints, owners).

**Why:** On 2026-12-17 I started writing the setup-foundation spec straight after the user asked to "start planning", and the user stopped me: specs and scope only after they decide.
**How to apply:** "Start planning" means "bring me the decisions", not "write the specs". See [[feedback-no-unconfirmed-additions]] and [[feedback-short-replies]].

**Update 2026-12-21 (fast process, approved by the user):** to save time, the user now wants specs drafted straight away, per feature, with my recommendations marked [PROPOSED] (background agents can draft features in parallel). The user reviews ONE short table per feature (5–10 user- or business-visible decisions); "ok" accepts it, which turns those rows CONFIRMED. Small technical details stay PROPOSED in design.md. The user still owns every decision; nothing is CONFIRMED without their answer.
**Update 2026-12-21 (later):** speed must not hide doubts. Every point I'm unsure about goes to the user as a question (options + recommendation), with no row cap and no silent guesses: the user needs to understand every detail because the team will ask. Task owners are TBD until the user assigns them.
**Correction 2026-12-21:** The user's way of working: FIRST list a feature's sub-features (what's in / out, one line each) and get the user's OK on the list, THEN create the spec from that list. Don't hand over spec drafts with big question tables; the user rejected that ("we don't work like that").
**Rule reaffirmed 2026-12-23:** even when the user is in a hurry and says "just write all the specs", write ONLY what has been discussed AND confirmed. Undiscussed parts are never written, not even marked PROPOSED. To speed things up, ask the pending questions in one compact list instead.

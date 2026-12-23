---
title: Tagging
decision: mixed
dev: not-started
updated: 2026-12-24
---

# Tagging

> Up: [Features](README.md) · Related: [Unified inbox](unified-inbox.md), [Connectors](connectors.md)

- `[CONFIRMED]` Tags say **what product, or what product category, the customer wants**, for example "Electronics" or "iPhone 16". They are not lead stages like "interested" or "support".
- `[CONFIRMED]` The business describes each tag in plain language, and a classifier tags contacts automatically from those descriptions.
- `[CONFIRMED]` New businesses start with some **default tags**, so the feature is easy to understand. They can remove them and create their own.
- `[CONFIRMED]` Default tags = **2–3 example product categories** (for example *Electronics*, *Fashion*, *Home*). Businesses will replace them.
- `[CONFIRMED]` The classifier runs after each new customer message, and only changes tags when its confidence is high.
- `[CONFIRMED]` **Tags page**: list of tags with colour, description and contact count. Only the admin creates, edits and deletes tags. Why: keeps tag names tidy.
- `[CONFIRMED]` Anyone in the team can add or remove a tag on a contact. Tags added by the AI carry an AI mark (✨).
- `[CONFIRMED]` If a person removes a tag the AI added, the AI doesn't add it to that contact again. Why: people's corrections win.
- `[CONFIRMED]` A contact can have **several tags**. The AI adds further tags next to ones a person added.
- `[CONFIRMED]` Settings switch "AI adds tags automatically", **on by default**; when off, the team still tags by hand.
- `[CONFIRMED]` Maximum **50 tags** per business. Why: the AI reads the whole list each time; a long list is slower and less accurate.

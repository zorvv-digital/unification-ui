---
title: Meta compliance
decision: mixed
updated: 2026-12-17
---

# Meta compliance

> Up: [Meta integration](README.md) · Related: [Research: Meta platform](../../research/meta-platform.md)

`[CONFIRMED]` Following Meta's rules is critical. If we break them, **our customers' accounts get banned**. We must follow the regulations and keep up with Meta's updates.

## Rules the code must enforce

`[PROPOSED]` From the [research](../../research/meta-platform.md). Each one needs checking against Meta's current docs.

1. Free-form messages only within 24 hours of the customer's last message. After that:
   - WhatsApp: an approved template only;
   - Messenger: marketing messages only to people who opted in;
   - Instagram: nothing.
2. WhatsApp marketing only to contacts with a recorded opt-in.
3. The AI serves only its own business, a path to a human always exists, and customer data is never used to train AI models.
4. Respect each business's messaging limits.
5. Tokens are encrypted, and secrets are never stored in git.
6. Provide a data deletion instructions page (or a callback) and a privacy policy URL. We use the page.
7. One person reviews Meta's changelog every month.

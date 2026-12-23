---
title: "Research: Meta platform"
decision: confirmed
updated: 2026-12-17
---

# Research: Meta platform (as of December 2026)

> Up: [Research](README.md) · Related: [Meta integration](../integrations/meta/README.md), [Compliance](../integrations/meta/compliance.md), [0007](../decisions/0007-contact-identity.md)

Findings from web research on 2026-12-17. Recheck them against Meta's docs before building.

## WhatsApp onboarding (Tech Provider)

- A business connects through Embedded Signup. We receive the WABA ID, the phone number ID and a code, and our server exchanges the code for a business token. Next steps: subscribe to webhooks, then register the number. Source: [Meta: onboarding as a Tech Provider](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-customers-as-a-tech-provider)
- Embedded Signup v2 and v3 were deprecated on **October 15, 2026**. Use v4. (Same source.)
- **Coexistence:** a business keeps its WhatsApp Business app and also uses the API. Up to 6 months of one-to-one history can be imported, once, during onboarding. Source: [Meta: onboarding WhatsApp Business app users](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)

## WhatsApp user IDs (BSUID)

- WhatsApp users can now have usernames, and webhooks may contain only a business-scoped user ID (BSUID), with **no phone number**. Source: [Meta: business-scoped user IDs](https://developers.facebook.com/documentation/business-messaging/whatsapp/business-scoped-user-ids/)

## Instagram and Messenger

- Instagram API with Instagram Login uses the `instagram_business_manage_messages` permission. Apps serving other businesses need App Review for Advanced Access. Source: [Meta: Instagram app review](https://developers.facebook.com/documentation/business-messaging/instagram-messaging/app-review/apps-for-other-businesses)

## Broadcast rules by channel

- **Messenger:** marketing messages outside the 24-hour window go only to opted-in users, with a 24-hour cooldown. Recurring Notifications were retired. Source: [Meta: Messenger marketing messages](https://developers.facebook.com/docs/messenger-platform/marketing-messages)
- **Instagram:** no equivalent way to send outside the window. (Same research.)
- **Reply window, all channels (checked 2026-12-24):** 24 hours from the customer's last message; each new customer message opens it again. If the chat started from a Click-to-Messenger / Click-to-Direct ad, the first window may last up to 7 days. Source: [Meta: policy overview](https://developers.facebook.com/docs/messenger-platform/policy/policy-overview)
- **Human Agent tag (Instagram + Messenger):** a person can reply manually up to 7 days after the customer's last message. Needs App Review + business verification. For support that couldn't be finished within 24 hours; Meta's pages don't mention AI or promotional use, so treat both as not allowed. Source: [Meta: Human Agent](https://developers.facebook.com/docs/features-reference/human-agent)
- **WhatsApp:** outside the window, approved templates only.

## Messaging limits

- Since October 7, 2025, WhatsApp messaging limits apply per business portfolio, not per number. Source: [Meta: messaging limits](https://developers.facebook.com/documentation/business-messaging/whatsapp/messaging-limits)

## WhatsApp AI policy (2026)

- Since January 15, 2026, general-purpose AI assistants are banned. AI serving a business's own customers is allowed, but there must be a path to a human and no training on customer data. Later changes reported by blogs are unverified. Source (secondary): [summary](https://blog.getmanifest.ai/meta-whatsapp-ai-chatbot-policy/)

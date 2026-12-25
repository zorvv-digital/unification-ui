---
title: "Research: Meta platform"
decision: confirmed
updated: 2026-12-24
---

# Research: Meta platform (as of December 2026)

> Up: [Research](README.md) · Related: [Meta integration](../integrations/meta/README.md), [Compliance](../integrations/meta/compliance.md), [0007](../decisions/0007-contact-identity.md)

Findings from web research on 2026-12-17. Recheck them against Meta's docs before building.

## WhatsApp onboarding (Tech Provider)

- A business connects through Embedded Signup. We receive the WABA ID, the phone number ID and a code, and our server exchanges the code for a business token. Next steps: subscribe to webhooks, then register the number. Source: [Meta: onboarding as a Tech Provider](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-customers-as-a-tech-provider)
- Embedded Signup v2 and v3 were deprecated on **October 15, 2026**. v4 still works, no end date. **v5 is the latest** (released 2026-10-20), so build on v5. Source: [Meta: versions](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/versions)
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

## Connecting in practice (checked 2026-12-24: Meta docs + companies that already do it)

**WhatsApp with the phone app (Coexistence)**
- Needs WhatsApp Business app 2.24.17 or newer. History: last 6 months, only if the business agrees to share it, and we must start the import within 24 hours or they connect again. ([Meta](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users))
- The connection ends if the phone app isn't used for about 14 days. Reported by the `account_update` webhook. (Meta, same page; [360dialog](https://docs.360dialog.com/docs/hub/embedded-signup/whatsapp-coexistence) tells customers to open it at least every 13 days.)
- Changes in the phone app: linked devices are unlinked and must be linked again; broadcast lists become read-only; disappearing messages are turned off in 1:1 chats; group chats aren't synced. (Meta, same page)
- Speed limit 20 messages per second. (Meta, same page)
- The business must add its own payment method at Meta; Meta bills it for messages. ([Meta](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/overview))
- 360dialog: the app account must be active for at least 7 days first, 30 recommended.
- **UAE: very likely works; Meta has no official country list.** Providers that name exceptions list only Nigeria and South Africa: [Alibaba Cloud](https://www.alibabacloud.com/help/doc-detail/2990523.html) (updated 2026-12-22, goes by the phone app's number), [Gallabox](https://gallabox.com/whatsapp-coexistence-update), [waiaconnect](https://waiaconnect.com/en/guides/coexistence-countries) (also sanctioned regions; "rest of the world: available"). [Whautomate](https://whautomate.com/whatsapp-coexistence) lists the UAE as supported; [ChatDaddy](https://chatdaddy.tech/blog/whatsapp-crm-uae) sells it to UAE businesses. [Noursky](https://noursky.com/insights/whatsapp-coexistence-business-app-and-api/) warns that provider lists contradict each other. No named UAE customer case found. Still test with a real UAE number.
- Developers report signup failing since October with "can't onboard customers right now", no Meta answer ([thread](https://developers.facebook.com/community/threads/1403894925145722/)). So test our own Meta app early.
- Developer reports: replies typed in the phone app go missing if the app isn't subscribed to `smb_message_echoes` ([example fix](https://github.com/wesley956/PedeAqui/pull/1100)); an interrupted signup can leave no webhook subscription at all ([write-up](https://dev.to/martinmunozb/error-1690130-en-whatsapp-business-coexistence-como-recupere-los-webhooks-tras-un-embedded-signup-3m4m)). So check the subscription after every connect.

**Instagram**
- Business or creator account; no Facebook Page needed with Instagram login. Token lasts 60 days and must be refreshed before that. ([overview](https://developers.facebook.com/docs/instagram-platform/overview), [login](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login))
- The business must switch on "Allow access to messages" under Connected tools in the Instagram app. ([Meta](https://developers.facebook.com/docs/instagram-messaging/get-started), [Intercom](https://www.intercom.com/help/en/articles/6139045-instagram-app))

**Messenger**
- Facebook Login for Business is Meta's preferred login for tech providers. The person needs message access on the Page. Page tokens have no fixed end date but can stop, for example after a password change, and Meta doesn't tell us. ([login](https://developers.facebook.com/docs/facebook-login/facebook-login-for-business), [errors](https://developers.facebook.com/docs/facebook-login/access-tokens/debugging-and-error-handling))

**Data deletion**: the app must give Meta either a callback URL or a page with instructions. ([Meta](https://developers.facebook.com/docs/development/create-an-app/app-dashboard/data-deletion-callback))

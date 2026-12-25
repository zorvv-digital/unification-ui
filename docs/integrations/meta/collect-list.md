---
title: What to collect from the Meta dashboard
decision: proposed
updated: 2026-12-25
---

# What to collect from the Meta dashboard

> Up: [Meta integration](README.md) · Related: [Our Meta setup](setup.md), [Accounts and keys](../../process/accounts-and-keys.md), [Full setup steps](../../../openspec/changes/meta-channel-connection/design.md#manual-steps-person-confirmed)

For milestone 2. Nothing here holds up milestone 1. Who: the PM, on developers.facebook.com, with Claude in the browser. Needs Verde's access to the app.

## You do, not Claude

- Log in, two-factor code, "I'm not a robot".
- Press "Show" on a secret and copy it straight into the password manager. Never into a chat, a document or GitHub.

## A. Look and write down (safe, changes nothing)

| # | What | Where it usually is | Setting name | Secret? |
|---|---|---|---|---|
| 1 | App name, App ID | App settings → Basic | `META_APP_ID` | no |
| 2 | App Secret | App settings → Basic | `META_APP_SECRET` | **yes** |
| 3 | App mode: Live or Development | top of the dashboard | | no |
| 4 | Our role on the app: admin or developer | App roles | | no |
| 5 | Is the business verified? | Business settings, or App settings → Basic | | no |
| 6 | Status of each permission (list below) | App Review → Permissions and features | | no |
| 7 | Which products are added: WhatsApp, Messenger, Instagram, Facebook Login for Business, Webhooks | left menu | | no |
| 8 | Instagram App ID | Instagram → API setup with Instagram login | `INSTAGRAM_APP_ID` | no |
| 9 | Instagram App Secret | same page | `INSTAGRAM_APP_SECRET` | **yes** |
| 10 | Existing login configurations: name, type, ID | Facebook Login for Business → Configurations | `META_WA_CONFIG_ID`, `META_FB_LOGIN_CONFIG_ID` | no |
| 11 | Current webhook address, if any | Webhooks | | no |
| 12 | Test number: phone number ID, WhatsApp account ID | WhatsApp → API setup | | no |
| 13 | Privacy policy address, data deletion address | App settings → Basic | | no |

**Permissions to check** (approved, waiting or missing): `whatsapp_business_management` · `whatsapp_business_messaging` · `business_management` · `pages_show_list` · `pages_messaging` · `pages_manage_metadata` · `instagram_business_basic` · `instagram_business_manage_messages` · **Human Agent** (a person can reply for 7 days on Instagram and Messenger).

## B. Later, when our backend has a web address

These change the app, so not now: create missing login configurations, set the redirect and webhook addresses, choose webhook events, set the deauthorize and data deletion addresses. Steps: the full setup steps linked above.

## C. We make these ourselves

`META_WEBHOOK_VERIFY_TOKEN` (any long random text) · `TOKEN_ENCRYPTION_KEY` (command in the full setup steps) · `META_GRAPH_VERSION` = `v27.0`.

## D. From others

| From | What |
|---|---|
| Verde | access to the Meta app |
| Seven Sky | a UAE number that uses the WhatsApp Business phone app |
| PM | the email address for "Delete your data" |

## Message for Claude in the browser

> I'm logged in to developers.facebook.com. Open our app and collect information only. **Don't change, create, save, submit or delete anything.** Don't press "Show" on any secret and don't read or repeat a secret: tell me which page it's on and I'll copy it myself. Collect: 1) app name and App ID, 2) Live or Development mode, 3) my role on the app, 4) whether the business is verified, 5) which products are added, 6) under App Review → Permissions and features, the status of: whatsapp_business_management, whatsapp_business_messaging, business_management, pages_show_list, pages_messaging, pages_manage_metadata, instagram_business_basic, instagram_business_manage_messages, Human Agent, 7) the Instagram App ID, 8) every Facebook Login for Business configuration: name, type, ID, 9) the current webhook address and events, 10) the WhatsApp test number's phone number ID and WhatsApp Business Account ID, 11) the privacy policy and data deletion addresses. Give me one table: item, value, page. Write "not found" for anything you can't see; don't guess.

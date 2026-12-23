# Proposal: campaigns

> Docs: [Campaigns](../../../docs/product/features/campaigns.md) · [Contacts](../../../docs/product/features/contacts.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [Broadcast rules](../../../docs/research/meta-platform.md#broadcast-rules-by-channel) · [Roles](../../../docs/product/roles.md)

## Why

Businesses send one offer to many customers, and a birthday offer by itself. WhatsApp allows this only with approved templates and people who agreed.

## What Changes

- One "Campaigns" menu, 3 tabs: Campaigns · Templates · Birthday offer. Instagram and Messenger greyed out with the reason.
- Templates written in our app with a live preview, sent to Meta for approval; status + Meta's reason; "Fix and resend".
- New campaign in 4 steps: message → send to → test send → now or schedule.
- Draft, edit, cancel (→ draft), stop, duplicate, retry failed, results.
- Birthday offer: admin sets up once, sent yearly.

**Out:** bulk messages on Instagram/Messenger (Meta's rules), calendar view, cost estimate, imported audiences, other automatic rules than birthday.

## Capabilities

### New Capabilities
- `campaigns/templates`, `campaigns/broadcasts`, `campaigns/birthday-offer`

### Modified Capabilities
- None.

## Impact

- Tables: `templates`, `campaigns`, `campaign_recipients`, `birthday_offers`, `birthday_sends`.
- Depends on `meta-channel-connection`, `contacts`, `tagging`, `unified-inbox`, `identity-and-access`.

# Proposal: campaigns

> Docs: [Campaigns](../../../docs/product/features/campaigns.md) · [Contacts](../../../docs/product/features/contacts.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [Research: broadcast rules](../../../docs/research/meta-platform.md#broadcast-rules-by-channel) · [Roles](../../../docs/product/roles.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

Businesses reach many customers at once (offers) and send personalised rule-based messages (birthday offer). WhatsApp allows this only with approved templates and opt-in.

## What Changes

- WhatsApp templates created in our app, submitted to Meta, status synced.
- Broadcast campaigns: template + audience + variables, send now or scheduled.
- Test send to one contact before sending to all.
- Birthday rule: daily automatic send on the contact's birthday.
- Results: per-recipient status + totals.
- Opt-in enforced; messaging limits respected; R6 permission.

**Out:** Instagram/Messenger broadcasts (not allowed / limited). Contact import + custom fields (`contacts`). Channel connection + webhook receipt (`meta-channel-connection`). Billing (`plans-and-usage`).

## Capabilities

### New Capabilities
- `campaigns/templates`: create, submit, sync status, list.
- `campaigns/broadcasts`: audience, variables, test send, schedule, send, results.
- `campaigns/rules`: birthday rule.

### Modified Capabilities
- None.

## Impact

- Tables: `templates`, `campaigns`, `campaign_recipients`.
- Jobs: `submit_template`, `run_campaign`, `send_campaign_batch`, `birthday_rule_daily`.
- Meta Graph API: message templates + template status webhook.
- Depends on `meta-channel-connection`, `contacts`, `unified-inbox` (messages), `identity-and-access` (R6).
- Owner: TBD.

---
title: Data model (sketch)
decision: proposed
updated: 2026-12-17
---

# Data model (sketch)

> Up: [Architecture](README.md) · Related: [Ports](ports.md), [0007 contact identity](../decisions/0007-contact-identity.md), [0004 pricing](../decisions/0004-pricing-model.md)

`[PROPOSED]` A first sketch only. Each module spec will refine its own tables.

## Rules

`[CONFIRMED]`

- Every business table has `workspace_id`, and every query filters on it.
- IDs are UUIDs. Times are stored in UTC and shown in the business's timezone.
- **The phone number is never a key** ([why](../decisions/0007-contact-identity.md)).

## Main tables

```
users, workspaces, roles(permissions), memberships(user, workspace, role, rules)
channel_accounts(workspace, type wa|ig|fb, external_id, token_encrypted, status)
contacts(workspace, name, phone?, email?, fields jsonb, consent jsonb)
channel_identities(contact, channel_account, external_user_id, phone?, username?)
conversations(workspace, contact, channel_account, assigned_to?, ai_enabled,
              handover jsonb?, window_expires_at)
messages(conversation, direction, sender_type, type, body, media?, external_id, status)
raw_webhook_events(payload, processed_at?, error?)
tags, contact_tags(source ai|user)
agents(config jsonb), agent_versions, instructions(name, description, body_md)
files, products
templates, campaigns, campaign_sends
plans, plan_entitlements, usage_events
audit_log
```

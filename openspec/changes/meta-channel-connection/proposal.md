# Proposal: meta-channel-connection

> Docs: [Meta integration](../../../docs/integrations/meta/README.md) · [Setup](../../../docs/integrations/meta/setup.md) · [How it works](../../../docs/integrations/meta/how-it-works.md) · [Compliance](../../../docs/integrations/meta/compliance.md) · [Research](../../../docs/research/meta-platform.md) · [Roles](../../../docs/product/roles.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

No channel = no inbox. A business must connect WhatsApp (incl. Coexistence), Instagram and Messenger; we must receive every Meta webhook safely and hand it to the inbox and contacts modules.

## What Changes

- Connect flows: WhatsApp (Embedded Signup v5, Coexistence), Instagram (Business Login for Instagram), Messenger (Facebook Login for Business → pick Page).
- `channel_accounts`: one row per connected number / IG account / Page; encrypted token; status.
- One webhook endpoint for all three objects: verify handshake, `X-Hub-Signature-256` check, raw store, async processing job.
- Normalise inbound events → hand off to `contacts` + `unified-inbox`.
- Coexistence: contacts sync + 6-month history import (once), echoes of messages sent from the phone app.
- Disconnect, reconnect, token refresh (Instagram), status/health from Meta events.
- `Channel` port + Meta adapter (send text/media/template) used by inbox and campaigns.
- Webhook subscription checked after every connect; lost connections shown and alerted.
- App-deauthorize callback.
- Public "Delete your data" page; we delete by hand with a script.
- Developer step-by-step Meta setup guide (Manual steps).

**Out:** storing/displaying messages (unified-inbox), contacts storage (contacts), template creation UI (campaigns), automatic data-deletion callback, AI replies (ai-agent-runtime).

## Capabilities

### New Capabilities
- `channels/connection`: connect, list, disconnect, reconnect channels.
- `channels/webhooks`: receive, verify, store, process Meta webhooks.
- `channels/sending`: `Channel` port + Meta adapter.
- `channels/data-deletion`: public instructions page + delete script.

### Modified Capabilities
- None.

## Impact

- Tables: `channel_accounts`, `meta_connect_sessions`, `webhook_events`.
- Port/adapter: `Channel` / Meta Graph API.
- Env: `META_APP_ID`, `META_APP_SECRET`, `META_WEBHOOK_VERIFY_TOKEN`, `META_GRAPH_VERSION`, `META_WA_CONFIG_ID`, `META_FB_LOGIN_CONFIG_ID`, `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET`, `TOKEN_ENCRYPTION_KEY`, `DATA_DELETION_EMAIL`.
- Deps `[PROPOSED]`: `httpx`, `cryptography` (Fernet). Web: Facebook JS SDK (script tag).
- Depends on `setup-foundation`, `identity-and-access`.

# Proposal: ai-agent-runtime

> Docs: [AI agents](../../../docs/product/features/ai-agents.md) · [AI controls](../../../docs/product/features/ai-controls.md) · [Handover](../../../docs/product/features/handover.md) · [Playbook](../../../docs/product/features/playbook.md) · [Roles](../../../docs/product/roles.md) · [0002](../../../docs/decisions/0002-agent-framework.md) · [0003](../../../docs/decisions/0003-llm-provider.md) · [Ports](../../../docs/architecture/ports.md) · [Meta compliance](../../../docs/integrations/meta/compliance.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

The core product: an AI salesperson that replies to customers on every channel, follows the business's playbook, hands over to humans, and can be switched off.

## What Changes

- One agent per business; config in `agents.config` (JSONB).
- LLM provider + model per business in DB (`llm_settings`), behind the `LLM` port.
- Agno behind the `AgentRuntime` port.
- Reply pipeline: inbound customer message → job → gate checks → build context → run agent with tools → send reply → record run.
- AI switches: account, platform, chat.
- AI active hours (time windows).
- Handover: AI decides via `handover` tool; marker + reason; context injection on later turns; resolve action.
- Fixed compliance guard rails (business-only, path to human).

**Out:** builder agent, test chat, publishing, config edit UI (`playground`). Connector tools content (`agent-connectors`). Tag classifier (`tagging`). Conversations/messages/send (`unified-inbox`). Usage limits (`plans-and-usage`). Platform admin UI (`platform-admin`).

## Capabilities

### New Capabilities
- `ai/agent-runtime`: agent config, LLM settings, reply pipeline, runs.
- `ai/ai-controls`: account/platform/chat switches, active hours.
- `ai/handover`: handover tool, marker, context injection, resolve.

### Modified Capabilities
- None.

## Impact

- Tables: `agents`, `llm_settings`, `ai_switches`, `active_hours`, `handovers`, `agent_runs`.
- Ports: `LLM`, `AgentRuntime`, `Tools` (registry).
- Deps `[PROPOSED]`: `agno`, `openai`, `google-genai`, `cryptography` (Fernet).
- Depends on: `setup-foundation`, `identity-and-access`, `unified-inbox`.

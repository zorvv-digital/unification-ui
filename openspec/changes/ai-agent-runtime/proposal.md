# Proposal: ai-agent-runtime

> Docs: [AI agents](../../../docs/product/features/ai-agents.md) · [AI controls](../../../docs/product/features/ai-controls.md) · [Handover](../../../docs/product/features/handover.md) · [Switch rules](../../../docs/research/ai-switch-rules.md) · [Prompt research](../../../docs/research/sales-agent-prompt.md) · [0002](../../../docs/decisions/0002-agent-framework.md) · [0003](../../../docs/decisions/0003-llm-provider.md) · [0011](../../../docs/decisions/0011-llm-structured-outputs.md)

## Why

The core product: an AI salesperson that answers customers, follows the business's playbook and brings in a person when needed.

## What Changes

- One agent per business, run with Agno from sections stored in the database; LLM provider per business.
- Reply pipeline through the job queue: gates → wait → re-check → reply.
- AI switches (business, platform, chat), active hours + away message, reply delay, human-first timer.
- The chat always shows why the AI didn't reply.
- Handover tool with reason + message, Resolve.
- "Reply with AI" draft button.
- Images read; voice notes go to a speech-to-text port with no provider yet.
- Failed chats flagged; admin Retry.
- AI use recorded; developer-only debug log.

**Out:** order confirmation, Shopify, credit limits (v2), extra safety LLM call, advanced analytics, locks/overrides on switches.

## Capabilities

### New Capabilities
- `ai/agent-runtime`, `ai/ai-controls`, `ai/handover`

### Modified Capabilities
- None.

## Impact

- Tables: `agents`, `llm_settings`, `ai_settings`, `ai_platform_switches`, `handovers`, `ai_runs`, `ai_debug_log`.
- Ports: `LLM`, `AgentRuntime`, `SpeechToText`.
- Depends on `identity-and-access`, `unified-inbox`. Used by `agent-connectors`, `playground`, `tagging`.

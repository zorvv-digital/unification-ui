# Proposal: playground

> Docs: [Playground](../../../docs/product/features/playground.md) · [Playbook](../../../docs/product/features/playbook.md) · [AI agents](../../../docs/product/features/ai-agents.md) · [Connectors](../../../docs/product/features/connectors.md) · [Roles R7](../../../docs/product/roles.md) · [0002](../../../docs/decisions/0002-agent-framework.md) · [Spec plan #8](../../../docs/plan/spec-plan.md)

## Why

Sales playbook = core product. Businesses set up + train their one sales agent here by chatting with a builder agent, then test before customers see it.

## What Changes

- `/playground` page: builder chat · test chat · draft/published bar · playbook panel.
- Builder agent: reads business message → edits agent config (JSONB) via tools. `[CONFIRMED]`
- Test chat: simulate a customer against the config; no real channel send. `[CONFIRMED]` (test behaviour)
- Playbook in config: stages, generic sales rules (admin toggles), file rules ("send brochure first").
- `[PROPOSED]` Draft vs published config versions; publish; restore old version.

**Out:** agent runtime/reply pipeline, LLM port, AI switches, handover logic (`ai-agent-runtime`). Instructions/files/products CRUD (`agent-connectors`). Tags (`tagging`).

## Capabilities

### New Capabilities
- `playground/builder-agent`: chat that edits draft config.
- `playground/test-chat`: simulated customer conversation.
- `playground/publishing`: draft → published versions, restore.
- `playground/playbook`: stages, sales rules, file rules in config.

### Modified Capabilities
- None.

## Impact

- Tables: `agent_config_versions`, `playground_sessions`, `playground_messages`.
- Uses: `agents`, `AgentRuntime`, `LLM` (`ai-agent-runtime`); `instructions`, `files`, `products` (`agent-connectors`).
- Permission R7 gates writes. Owner: TBD. Depends on `ai-agent-runtime`, `agent-connectors`.

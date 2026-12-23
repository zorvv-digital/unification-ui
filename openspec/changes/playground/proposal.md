# Proposal: playground

> Docs: [Playground](../../../docs/product/features/playground.md) · [Playbook](../../../docs/product/features/playbook.md) · [AI agents](../../../docs/product/features/ai-agents.md) · [0011](../../../docs/decisions/0011-llm-structured-outputs.md)

## Why

The business shapes its AI by talking, not by writing prompts.

## What Changes

- Chat with the current agent, as a customer would.
- **Report** on any AI reply: write what was wrong → the builder agent fixes the prompt.
- Prompt in sections; locked rules can't be changed.
- Changes apply at once; no Publish step.
- "Save this version", easy revert; unsaved versions deleted after 30 days.

**Out:** drafts and publishing, editing the raw prompt by hand.

## Capabilities

### New Capabilities
- `playground/test-chat`, `playground/builder-agent`, `playground/versions`

### Modified Capabilities
- None.

## Impact

- Tables: `agent_versions`, `playground_messages`. Writes `agents.sections`.
- Depends on `ai-agent-runtime`, `agent-connectors`.

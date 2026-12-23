# Proposal: tagging

> Docs: [Tagging](../../../docs/product/features/tagging.md) · [Contacts](../../../docs/product/features/contacts.md) · [0011](../../../docs/decisions/0011-llm-structured-outputs.md)

## Why

The team sees which product or category each customer wants without reading every chat. Campaigns pick people by tag.

## What Changes

- Tags page: colour, name, description, contact count; admin manages.
- Anyone in the team adds/removes tags on a contact.
- AI adds tags after each customer message, only when confident; marked ✨.
- Switch "AI adds tags automatically", on by default.

**Out:** lead stages as tags, tagging old chats when a tag is created.

## Capabilities

### New Capabilities
- `tagging/tags`, `tagging/classifier`

### Modified Capabilities
- None.

## Impact

- Tables: `tags`, `contact_tags`, `contact_tag_blocks`, plus `workspaces.auto_tagging`.
- Depends on `contacts`, `unified-inbox`, `ai-agent-runtime` (LLM port).

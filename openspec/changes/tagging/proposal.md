# Proposal: tagging

> Docs: [Tagging](../../../docs/product/features/tagging.md) · [Unified inbox](../../../docs/product/features/unified-inbox.md) · [Roles](../../../docs/product/roles.md) · [Data model](../../../docs/architecture/data-model.md) · [Spec plan #9](../../../docs/plan/spec-plan.md)

## Why

Businesses need to see at a glance which product/category each customer wants, without reading every chat. Tags also feed inbox filters and campaign audiences.

## What Changes

- Tag definitions per business: name + plain-language description. `[CONFIRMED]`
- 2–3 default example category tags on new businesses (Electronics, Fashion, Home); removable. `[CONFIRMED]`
- AI classifier after each customer message; changes tags only when confident. `[CONFIRMED]`
- Manual add/remove of tags on a contact.
- Tag filter for inbox list; tag chips on chats.
- `/settings/tags` page.

**Out:** inbox list endpoint itself (`unified-inbox`), contacts (`contacts`), campaign audience builder (`campaigns`), LLM port (`ai-agent-runtime`).

## Capabilities

### New Capabilities
- `tagging/tags`: tag CRUD, defaults, manual tagging, filter.
- `tagging/classifier`: automatic tagging from tag descriptions.

### Modified Capabilities
- None.

## Impact

- Tables: `tags`, `contact_tags`, `classifier_runs`, `tagging_settings`.
- Job: `classify_contact` (Procrastinate).
- SSE event: `contact.tags_changed`.
- Owner: TBD. Depends on `contacts`, `ai-agent-runtime`.

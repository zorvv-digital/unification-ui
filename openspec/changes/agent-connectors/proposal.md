# Proposal: agent-connectors

> Docs: [Connectors](../../../docs/product/features/connectors.md) · [Offers](../../../docs/product/features/offers.md) · [Playbook](../../../docs/product/features/playbook.md) · [Roles](../../../docs/product/roles.md)

## Why

The AI may only say what the business has given it. This is where the business gives it.

## What Changes

- **Knowledge** menu with tabs Products · Files · Instructions · Offers.
- Products one by one or by CSV import.
- Files with one-click inline rename.
- Instructions: the AI sees name + description, reads the text when relevant. No RAG.
- Offers with dates, on/off, products; the AI confirms only these.
- Agent tools for all four.

**Out:** Shopify, Gmail, MCP; contact import; offers created by the AI.

## Capabilities

### New Capabilities
- `ai/products`, `ai/files-library`, `ai/instructions`, `ai/offers`

### Modified Capabilities
- None.

## Impact

- Tables: `products`, `product_imports`, `files`, `instructions`, `offers`, `offer_products`. Port: `Storage`.
- Depends on `identity-and-access`, `ai-agent-runtime`, `unified-inbox`.

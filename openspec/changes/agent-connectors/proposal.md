# Proposal: agent-connectors

> Docs: [Connectors](../../../docs/product/features/connectors.md) · [Playbook](../../../docs/product/features/playbook.md) · [AI agents](../../../docs/product/features/ai-agents.md) · [Roles](../../../docs/product/roles.md) · [Ports](../../../docs/architecture/ports.md) · [Spec plan](../../../docs/plan/spec-plan.md)

## Why

The agent needs business knowledge and actions: product facts, files to send, and playbook text, without RAG.

## What Changes

- **Products catalog**: CRUD + CSV import; agent tools `search_products`, `get_product`.
- **Files library**: upload PDFs/images with name + description; agent tool `send_file`.
- **Instructions**: named plain-text docs (name + description always visible to agent; body read on demand) via tool `read_instruction`.
- `instruction_index(workspace)` for the runtime's system prompt.
- `Storage` port + adapter.

**Out:** Shopify, Gmail, MCP (after v1). Builder-agent editing (`playground`). Sending media over Meta (`unified-inbox`/`meta-channel-connection`). Product categories as tags (`tagging`).

## Capabilities

### New Capabilities
- `ai/products`: catalog CRUD, import, search tools.
- `ai/files-library`: upload, manage, send_file tool.
- `ai/instructions`: CRUD, index, read_instruction tool.

### Modified Capabilities
- None.

## Impact

- Tables: `products`, `files`, `instructions`.
- Ports: `Storage`; tools registered in `Tools` registry (`ai-agent-runtime`).
- Deps `[PROPOSED]`: `boto3` (S3-compatible storage), `python-multipart`.
- Depends on: `setup-foundation`, `identity-and-access`, `ai-agent-runtime` (Tools port).

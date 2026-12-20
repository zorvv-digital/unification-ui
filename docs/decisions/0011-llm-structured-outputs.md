---
title: "0011: LLM structured outputs"
decision: mixed
updated: 2026-12-21
---

# 0011: LLM structured outputs

> Up: [Decisions](README.md) · Related: [0003 LLM provider](0003-llm-provider.md), [Ports](../architecture/ports.md)

- `[CONFIRMED]` Wherever we need JSON from an LLM, use the provider's **structured outputs** feature in the API call with a **JSON schema**. Never rely on a prompt saying "respond in JSON".
- `[CONFIRMED]` The schema must hold even if a prompt (e.g. a customer message) asks for a different format or plain text.
- `[PROPOSED]` The LLM port exposes one call, e.g. `complete_json(messages, schema)`; each adapter maps it to its provider's native feature.
- `[OPEN]` Check each provider supports strict JSON schema (OpenAI yes; Gemini response schema; DeepSeek via DeepInfra to verify).

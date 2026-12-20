---
title: "0003: LLM provider"
decision: confirmed
updated: 2026-12-17
---

# 0003: LLM provider

> Up: [Decisions](README.md) · Related: [Ports](../architecture/ports.md)

- `[CONFIRMED]` The LLM sits behind a **port and adapter**.
- `[CONFIRMED]` **Each business can use a different provider and model**, for example OpenAI, cheaper models like DeepSeek through providers such as DeepInfra, or Gemini.
- `[CONFIRMED]` This configuration is stored in the **database**, not in `.env`.
- `[CONFIRMED]` Start with a generic default and tune later.
- `[PROPOSED]` API keys stored in the database are encrypted.

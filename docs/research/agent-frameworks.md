---
title: "Research: agent frameworks"
decision: confirmed
updated: 2026-12-17
---

# Research: agent frameworks

> Up: [Research](README.md) · Related: [0002 agent framework](../decisions/0002-agent-framework.md)

Findings from web research on 2026-12-17.

## Hermes Agent (Nous Research)

- Built around skills: it creates and improves skills from experience. Skills use the open `SKILL.md` format. Source: [Hermes docs](https://hermes-agent.nousresearch.com/docs)
- It can be used as a Python library through the `AIAgent` class. It is installed from GitHub, not from PyPI, and the docs suggest a fresh agent per task for thread safety. Source: [Hermes Python library guide](https://hermesagent.com/docs/guides/python-library)
- State lives in per-profile folders and a SQLite database on one machine. Source: [Hermes profiles](https://hermes-agent.nousresearch.com/docs/user-guide/profiles)
- Built as a self-hosted personal agent: CLI, desktop app and messaging gateway. No multi-tenant SaaS setup is documented.

## Agno

- Supports skills in the Agent Skills (`SKILL.md`) format, with names and descriptions in the prompt and full instructions loaded on demand. Source: [Agno skills](https://docs.agno.com/skills/overview)
- A Python package that supports Postgres session storage and multi-agent teams.

## Questions research didn't answer

- How Hermes performs with many businesses served at once, and whether skills can be loaded from a database instead of folders. This needs a hands-on test ([0002](../decisions/0002-agent-framework.md)).

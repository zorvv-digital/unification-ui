# Architecture

> Up: [Start here](../README.md) · Related: [Decisions](../decisions/README.md)

`[PROPOSED]` One FastAPI backend, one Next.js PWA and Postgres (background jobs run inside the backend), all on a single VPS. Every external vendor (LLM, agent framework, Meta, queue) sits behind our own interface, so any of them can be swapped later.

| File | Contents | Decision | Dev |
|---|---|---|---|
| [system.md](system.md) | Processes and how they connect | proposed | not-started |
| [ports.md](ports.md) | Ports and adapters: how vendors stay swappable | mixed | not-started |
| [modules.md](modules.md) | Backend modules and what each covers | proposed | not-started |
| [data-model.md](data-model.md) | First sketch of the main tables | proposed | not-started |

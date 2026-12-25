# AI memory (portable)

Copy of the AI assistant's memory for this project, so work can continue on any device or AI tool.

## Resume on another device
1. Clone the repo and open it in your AI tool.
2. Say: **"Read ai-memory/ and docs/process/handoff.md, then continue from the State section."**

## Claude Code: restore as native memory (optional)
Copy every `.md` here (except this README) into:
`~/.claude/projects/<repo path with every : \ / and space replaced by - >/memory/`
Example: repo at `D:\work\unification-ui` → `~/.claude/projects/D--work-unification-ui/memory/`.

## For agents building code (Claude Duet and others)
- Use this folder as background only. `docs/` and `openspec/` win when they disagree.
- The `feedback-*` files are about talking with the PM (short, one question at a time, ask before deciding). While building milestone 1, follow [docs/plan/milestone-1.md](../docs/plan/milestone-1.md) instead: go on without waiting, note questions.

## Files
- `MEMORY.md`: the index
- `user-*`: who the PM is and how to talk to them
- `feedback-*`: how the PM wants the AI to work (most important)
- `unified-platform-*`: project overview and decisions (the repo docs are newer: docs/ is the source of truth)

Keep it in sync: when memory changes, copy it here again.

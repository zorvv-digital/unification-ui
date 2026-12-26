# Design: playground

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, codes, shapes = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` Builder agent built with Agno; output via structured outputs (0011).
- `[CONFIRMED]` The next run loads the prompt from the DB, so a change works at once, for real customers too.
- `[CONFIRMED]` Permission R7 (off by default) or admin.
- `[PROPOSED]` T1: sections `role`, `business`, `products`, `sales_flow`, `style`, `handover`, from the [prompt research](../../../docs/research/sales-agent-prompt.md); locked rules stay in code. Why: the builder can't touch what isn't stored.
- `[PROPOSED]` T2: every change creates a version automatically. Why: revert always works.

## Data model

```
agents               (ai-agent-runtime) sections jsonb · current_version_id
agent_versions       id · workspace_id · number int · sections jsonb · summary text · saved bool DEFAULT false · name NULL
                     · created_by · created_at · UNIQUE(workspace_id, number)
playground_messages  id · workspace_id · user_id · role ('customer'|'agent'|'report'|'builder') · content jsonb
                     · version_id NULL · created_at
```

## API endpoints

Base `/api/v1/workspaces/{wid}/playground`. Owner or `agent.edit`.

| Method | Path | Notes |
|---|---|---|
| GET | `/messages` | own chat |
| POST | `/messages` `{text}` | agent reply(ies) |
| DELETE | `/messages` | "New chat" |
| POST | `/messages/{id}/report` `{feedback}` | runs the builder |
| GET | `/versions` | newest first |
| POST | `/versions/{id}/save` `{name?}` | mark, never auto-deleted |
| POST | `/versions/{id}/revert` | becomes current as a new version |

```json
// report → 200
{ "summary": "Replies are now shorter and ask one question at a time.",
  "changed_sections": ["style"], "version": { "id": "v8", "number": 8 }, "undo_version_id": "v7" }
// nothing changed (locked rule, fact) → 200, `summary` says why
{ "summary": "This can't be changed: …", "changed_sections": [], "version": null, "undo_version_id": null }
```
`undo_version_id` `[PROPOSED]`: "Undo" = revert to it. All answers: [Screens and their APIs](../../../docs/plan/screens-and-apis.md#playground-milestone-3).

## Builder

Input: chat context, reported reply, feedback, current sections, names of files and instructions.
Output schema: `{"changes":[{"section":"<enum of editable sections>","new_text":"…"}],"summary":"…","cannot_do":null}`.

- Smallest change that fixes the complaint; keeps the rest of the section.
- Asked to break a locked rule → `cannot_do` explains why, nothing changes.
- Facts (price, policy) → tells the owner to add them in Knowledge. Why: prices in a prompt go stale.
- The developer of this feature writes the builder prompt from the "Builder rules" in the research.

## Screens and states

```
┌ Playground ───────────── [New chat] [Versions] ┐
│ You:   how much is the iPhone 16?              │
│ Agent: Hello! Thank you so much for…  [Report] │
│  ┌ What should be different? ────────────────┐ │
│  │ Too long. Just say the price.             │ │
│  │                    [Cancel] [Improve AI]  │ │
│  └───────────────────────────────────────────┘ │
│ ✓ Updated: replies are shorter.   [Undo]       │
└────────────────────────────────────────────────┘
```
- Note on top: "Changes apply to your live AI right away."
- **Versions** panel: number, summary, date, who; **Save this version**, **Revert**; note "Versions you don't save are deleted after 30 days."

| Action | Message |
|---|---|
| Saved | "Version 8 saved. It won't be deleted." |
| Revert (confirm) | "Go back to version 5? Your live AI will use it right away." |
| Locked rule | "This can't be changed: the AI must always let customers reach a person." |
| Builder failed | "Couldn't update the AI. Nothing was changed. Try again." |
| Agent failed | "The AI couldn't answer. Try again." |

## Background jobs

- `playground.cleanup`: daily; deletes unsaved versions older than 30 days, never the current one.

## Errors and edge cases

- Two people report at once → the second runs on the newest sections, one after the other.
- Invalid builder output → one more try, then "Nothing was changed".
- Section over 4,000 characters → builder must shorten it.
- Playground replies ignore switches and hours; handover and files show as cards, nothing is sent to customers.
- New business → starts with the default sections; first version = 1.

## Security

- Only editable sections in the schema; code rejects anything else.
- No channel is reachable from the playground runtime.
- Feedback and chat are data for the builder; all queries filter `workspace_id`.

## Manual steps

- Try 10 real complaints from a business owner before launch.

## AI-assistant steps

1. Scenario tests first with a fake builder. 2. Order: versions → test chat → builder → web.

## Cross-spec assumptions

- `ai-agent-runtime`: `AgentRuntime.run` with a sender that only records, `agents.sections`. `plans-and-usage`: `record_usage(kind="playground")`.

## Values to confirm

| # | Item | Proposed |
|---|---|---|
| V1 | Playground chat | each person has their own |
| V2 | "Undo" next to an update | same as revert to the previous version |

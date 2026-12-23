# Design: plans-and-usage

> Docs: see [proposal](proposal.md). Shared conventions: [identity-and-access](../identity-and-access/design.md#shared-conventions-all-changes).

Behaviour = `[CONFIRMED]` in docs unless marked. Columns, names = `[PROPOSED]` developer detail.

## Decisions

- `[CONFIRMED]` Code checks limits, never plan names; plans are data. Why: pricing can change without code.
- `[CONFIRMED]` No payments and no expiry in v1.
- `[PROPOSED]` T1: usage = append-only events with a unique key. Why: a retried job must not count twice.
- `[PROPOSED]` T2: the check locks the business's row while adding. Why: two people adding at once can't pass the limit.

## Data model

```
plans             id · key UNIQUE ('standard') · name · limits jsonb · is_default bool
workspaces        + plan_id FK (default plan at creation)
workspace_limits  workspace_id · key · value int · set_by FK users · updated_at · PK(workspace_id, key)
usage_events      id bigserial · workspace_id · kind ('ai_reply'|'reply_draft'|'playground'|'classifier') · model
                  · tokens_in · tokens_out · ref_id NULL · idempotency_key UNIQUE · created_at · INDEX(workspace_id, kind, created_at)
```
Seed: `{"members":20,"products":5000,"files":200,"instructions":50,"tags":50,"contact_fields":10}`.
Effective limit = `workspace_limits` value, else plan value.

## API endpoints

None public. Limits are seen where they apply ("5 of 20"); changed in [platform-admin](../platform-admin/design.md).

```
limit(wid, key) -> int
register_counter(key, fn(wid) -> int)            # owning module gives the live count
require_limit(wid, key, adding=1)                # raises 403 limit_reached
record_usage(wid, kind, model, tokens_in, tokens_out, ref_id, idempotency_key)
count_usage(wid, kind, start, end) -> int
```
Error: `403 {"error":"limit_reached","message":"…","limit":20,"used":20}`.

## Screens and states

| Limit | Message |
|---|---|
| members | "You've reached 20 team members. Remove a member, or contact us to add more." |
| products | "You've reached 5,000 products. Delete some, or contact us to add more." |
| files | "You've reached 200 files. Delete some, or contact us to add more." |
| instructions | "You've reached 50 instructions. Delete one, or contact us to add more." |
| tags, contact_fields | texts in [tagging](../tagging/design.md) and [contacts](../contacts/design.md) |

The number always comes from the business's own limit.

## Background jobs

None. Callers record usage in their own job.

## Errors and edge cases

- Limit lowered below current use → nothing is removed; adding is blocked.
- Product CSV larger than the space left → refused before importing, with both numbers.
- Unknown key → error in development, never silently allowed.

## Security

- Limits written only by migration and platform admin. No message text in usage events.

## Manual steps

None.

## AI-assistant steps

1. Scenario tests first, including two parallel adds. 2. Migration + seed → service → wire into each module.

## Cross-spec assumptions

- Owning modules call `register_counter` and `require_limit`. `ai-agent-runtime`, `playground`, `tagging` call `record_usage`.

## Values to confirm

None.

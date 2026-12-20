# Tasks: tagging

Owner **TBD** (assign later). Format: `owner · hours · depends · tests first`.

## 1. Data

- [ ] 1.1 Migration: `tags`, `contact_tags`, `contact_tag_blocks`, `classifier_runs`, `tagging_settings`. — TBD · 2h · contacts migration · migration test (uniques, cascades)
- [ ] 1.2 Default tags hook on business creation (texts in code). — TBD · 1h · 1.1, identity-and-access · New business, Remove default tests

## 2. Tags API

- [ ] 2.1 Tag CRUD + limits + admin check. — TBD · 3h · 1.1 · Create, Duplicate name, Delete, Not admin, tag_limit tests
- [ ] 2.2 Contact tag add/remove (+ blocks) + SSE event. — TBD · 2h · 2.1 · Add, Remove AI tag tests
- [ ] 2.3 Settings endpoints. — TBD · 1h · 1.1 · settings tests
- [ ] 2.4 Isolation tests across all endpoints. — TBD · 1h · 2.1–2.3 · Foreign tag

## 3. Classifier

- [ ] 3.1 Prompt + result parsing + apply rules (threshold, user tags, blocks, foreign ids). — TBD · 3h · 2.2, ai-agent-runtime LLM port · Low confidence, Remove AI tag, User tag kept, Other business tags (fake LLM)
- [ ] 3.2 `classify_contact` job: debounce, skip reasons, retries, usage. — TBD · 3h · 3.1, unified-inbox hook, plans-and-usage · One message, Burst, Outbound only, Off, AI replies off, LLM down
- [ ] 3.3 Run-log cleanup job (90 days). — TBD · 1h · 1.1 · job test

## 4. Web

- [ ] 4.1 `/settings/tags` page (table, dialogs, switch, slider, read-only for sales). — TBD · 3h · 2.1, 2.3 · Vitest
- [ ] 4.2 Tag chips + filter in inbox list; chat panel tag editor with AI badge. — TBD · 3h · 2.2, unified-inbox UI · Vitest
- [ ] 4.3 Playwright: create tag → customer message (fake LLM) → chip appears → filter. — TBD · 2h · 4.1, 4.2, 3.2 · e2e

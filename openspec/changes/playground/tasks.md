# Tasks: playground

Owner **TBD** (assign later). Format: `owner · hours · depends · tests first`.

## 1. Data + schema

- [ ] 1.1 Pydantic config schema v1 + JSON Schema + default config + sales-rule catalogue. — TBD · 3h · ai-agent-runtime agents table · schema valid/invalid tests
- [ ] 1.2 Migration: `agent_config_versions`, `playground_sessions`, `playground_messages` (+ partial uniques). — TBD · 2h · 1.1 · migration test (one draft/one published)

## 2. Versions

- [ ] 2.1 Draft service: get/create draft, PATCH with revision, discard. — TBD · 3h · 1.2 · First draft, Concurrent edit, Discard tests
- [ ] 2.2 Publish + versions list/get/restore. — TBD · 3h · 2.1 · Publish, Nothing to publish, Restore, Draft not live tests
- [ ] 2.3 `compile_prompt(config)` (locked rules last; broken file rules skipped). — TBD · 2h · 1.1 · prompt snapshot tests

## 3. Builder

- [ ] 3.1 Builder tools (`get_config`, `apply_changes`, `list_files`, `list_instructions`) with allowed paths. — TBD · 3h · 2.1, agent-connectors · tool unit tests, Invalid change
- [ ] 3.2 Builder endpoint + session history + clear; builder system prompt v1. — TBD · 3h · 3.1, ai-agent-runtime runtime · Change tone, Add file rule, Unknown file, Question only (fake LLM)

## 4. Test chat

- [ ] 4.1 `SimulatedChannel` + test-session endpoints. — TBD · 3h · 2.2, ai-agent-runtime · Test draft, File send, Handover simulated, Reset, Channel simulation
- [ ] 4.2 Usage recording + allowance check + rate limit. — TBD · 2h · 4.1, plans-and-usage · Usage, plan_limit, 429 tests

## 5. Permissions + isolation

- [ ] 5.1 R7 checks on all writes; workspace isolation on all endpoints. — TBD · 2h · 3.2, 4.1 · No R7, every Other business scenario

## 6. Web

- [ ] 6.1 `/playground` layout (3 columns / mobile tabs), top bar, publish/history/discard. — TBD · 3h · 2.2 · Vitest components
- [ ] 6.2 Builder chat UI (change chips, typing, errors). — TBD · 3h · 3.2, 6.1 · Vitest
- [ ] 6.3 Test chat UI (target toggle, channel picker, cards). — TBD · 3h · 4.1, 6.1 · Vitest
- [ ] 6.4 Playbook panel (stages, rules toggles, file rules, broken warning). — TBD · 3h · 2.1, 6.1 · Vitest
- [ ] 6.5 Playwright: edit via builder → test → publish. — TBD · 2h · 6.2–6.4 · e2e

## 7. Jobs

- [ ] 7.1 Daily cleanup of test sessions > 30 days. — TBD · 1h · 1.2 · job test

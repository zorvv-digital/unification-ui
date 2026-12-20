# Tasks: ai-agent-runtime

Owner `TBD` (assigned later). Format: `owner · hours · depends · tests first`.

## 1. Data

- [ ] 1.1 Migration: `agents`, `llm_settings`, `ai_switches`, `active_hours`, `handovers`, `agent_runs` + constraints/indexes. — TBD · 3h · identity-and-access 2.1, unified-inbox (conversations) · migration test (uniques, partial unique, cascade)
- [ ] 1.2 Default agent + active_hours row on workspace create (hook in identity service). — TBD · 1h · 1.1 · "Default agent" scenario
- [ ] 1.3 Config Pydantic schema + defaults. — TBD · 2h · 1.1 · valid/invalid config tests

## 2. LLM settings

- [ ] 2.1 Fernet key util + `llm_settings` resolve (workspace → platform default); seed migration for default row. — TBD · 2h · 1.1 · override/default/decrypt-fail tests
- [ ] 2.2 Admin endpoints GET/PUT llm-settings (platform-admin auth dep). — TBD · 2h · 2.1 · "Key never returned", 403 non-admin

## 3. Ports and adapters

- [ ] 3.1 `LLM`, `AgentRuntime`, `Tools` ports + `FakeAgentRuntime`. — TBD · 2h · setup-foundation 1.2 · fake returns scripted reply/tool calls
- [ ] 3.2 Agno adapter: model mapping (OpenAI, DeepInfra via OpenAILike, Gemini), tool wiring, tool_call_limit, timeout, token counts. — TBD · 4h · 3.1 · unit with mocked model; opt-in `live_llm` tests

## 4. AI controls

- [ ] 4.1 `is_within(windows, tz, now)` incl. overnight + DST-free tz. — TBD · 2h · none · table-driven tests (inside/outside/overnight/disabled)
- [ ] 4.2 Switch service + effective `ai_state(conversation)`. — TBD · 2h · 1.1 · account/platform/chat precedence tests
- [ ] 4.3 Endpoints: GET ai-controls, PUT account/platform/active-hours/chat; assignee/claim rules; SSE `ai_switch.changed`. — TBD · 3h · 4.1, 4.2, identity roles · all ai-controls scenarios
- [ ] 4.4 Auto chat-off on human manual reply (hook from inbox send). — TBD · 1h · 4.2, unified-inbox send · scenario test

## 5. Pipeline

- [ ] 5.1 `on_inbound` → run row + delayed `agent.reply` job; supersede logic. — TBD · 2h · 1.1, setup-foundation jobs · "Burst batched"
- [ ] 5.2 Gate checks in order with skip reasons. — TBD · 2h · 4.2, 5.1 · "Gate blocks" per gate
- [ ] 5.3 Context builder (guard rails, config, instruction index, customer, handover note, last 30 msgs). — TBD · 3h · 1.3, agent-connectors index · snapshot tests of prompt
- [ ] 5.4 Run + send + record (tokens, usage event, SSE); re-check switches before send; split long replies. — TBD · 3h · 5.2, 5.3, 3.1 · "Reply sent", "Usage recorded", switched-off-during-run
- [ ] 5.5 Failure path: retries, `failed`, system note. — TBD · 2h · 5.4 · "LLM failure"

## 6. Handover

- [ ] 6.1 `handover` tool + open/append logic + SSE. — TBD · 2h · 5.4 · "Handover created", "Already open"
- [ ] 6.2 Resolve endpoint. — TBD · 1h · 6.1 · "Resolved", other business 404
- [ ] 6.3 Guard-rail + handover behaviour evals (fake → scripted; live opt-in: human requested, off-topic, business question after handover). — TBD · 3h · 5.3, 6.1 · compliance scenarios

## 7. UI

- [ ] 7.1 Settings → AI page (switches, active-hours editor). — TBD · 4h · 4.3 · Vitest states; Playwright toggle
- [ ] 7.2 Chat header AI toggle + handover banner/resolve; list badge (with inbox owner). — TBD · 3h · 4.3, 6.2, unified-inbox UI · Vitest states
- [ ] 7.3 Admin run-debug list (minimal table). — TBD · 2h · 5.4 · Vitest render

## 8. Isolation

- [ ] 8.1 Cross-business tests: tools, endpoints, SSE. — TBD · 2h · 4.3, 5.4, 6.2 · isolation scenarios

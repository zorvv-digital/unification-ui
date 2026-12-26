# Tasks: ai-agent-runtime

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Base

- [x] 1.1 Migration: agents, llm_settings, ai_settings, platform switches, handovers, ai_runs, ai_debug_log, conversation columns — TBD · 3h · unified-inbox 1.1 · defaults, one open handover
- [x] 1.2 LLM settings per business with default row and encrypted keys — TBD · 2h · 1.1 · override, default, key never returned
- [x] 1.3 LLM port with structured() and adapters for the providers in 0003, fake — TBD · 4h · 1.2 · schema enforced, provider error
- [x] 1.4 AgentRuntime port, Agno adapter, fake, tool registry with business from code — TBD · 4h · 1.3 · scripted run, tool call, other business
- [ ] 1.5 SpeechToText port with empty adapter; images to vision model — TBD · 2h · 1.4 · voice gives no reply, image passed

## 2. Prompt and handover design

- [ ] 2.1 Write and tune the base sales prompt from docs/research/sales-agent-prompt.md, adjusted to the confirmed docs (customer's language, 300 characters, ID numbers) — TBD · 4h · 1.4 · 30 test chats: off-topic, manipulation, false offer, Arabic, are you a bot. Written, with 47 test chats; **tuning waits for an AI key**
- [x] 2.2 Walk through real sales scenarios and finalise the handover reason list, update handover.md — TBD · 3h · 2.1 · one test chat per reason
- [x] 2.3 Prompt builder: order, contact, tags, time, handover, customer text as data — TBD · 3h · 2.1 · snapshot tests

## 3. Reply pipeline

- [ ] 3.1 Reply rule as pure functions: gates, reply_at, checks at reply time — TBD · 4h · 1.1 · one test per table row in design
- [ ] 3.2 ai.reply job: schedule, reschedule, run, re-check, send, usage — TBD · 4h · 3.1, 2.3, plans-and-usage 1.3 · Replied, Superseded, Human replied, Typing, Off during run
- [ ] 3.3 Active hours and away message once — TBD · 3h · 3.2 · Inside, Outside, Second message, Overnight, Next period
- [ ] 3.4 Failure flag, retry-all job with rate limit — TBD · 3h · 3.2 · Failed, Retry, Answered meanwhile, Rate limit
- [ ] 3.5 Debug log behind env and cleanup — TBD · 1h · 3.2 · on, off, cleanup

## 4. API

- [ ] 4.1 AI controls endpoints and chat switch rules, computed ai object — TBD · 4h · 3.1 · Owner, Salesperson, Unassigned, Not assignee, Other business
- [ ] 4.2 Handover tool, resolve, alert, live update — TBD · 3h · 2.2 · Created, Updated, Resolved, AI still replies
- [ ] 4.3 AI draft endpoint and typing endpoint — TBD · 2h · 2.3 · Draft not sent, Typing delays AI

## 5. Web

- [ ] 5.1 Settings AI controls page — TBD · 4h · 4.1 · validation, confirms
- [ ] 5.2 Chat header switch, reason line, warning triangle, team-only lines — TBD · 3h · 4.1 · one test per reason
- [ ] 5.3 Handover banner with Resolve, list marker, failed flag, admin retry banner — TBD · 3h · 4.2, 3.4 · states
- [ ] 5.4 Reply with AI button — TBD · 2h · 4.3 · fills composer, error
- [ ] 5.5 E2E: customer message gets an AI reply; person replies first; switch off; handover and resolve — TBD · 3h · 5.2, 5.3 · Playwright, fake LLM

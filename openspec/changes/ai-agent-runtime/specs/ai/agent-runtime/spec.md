# Spec Delta

## Purpose

One AI sales agent per business replies to inbound customer messages using the business's config, LLM settings and tools.

## ADDED Requirements

### Requirement: One agent per business
Each workspace SHALL have exactly one agent, created with default config when the workspace is created.

#### Scenario: Default agent
- **WHEN** a workspace is created
- **THEN** one `agents` row exists with default config and `status=draft`

#### Scenario: Second agent rejected
- **WHEN** code tries to insert a second agent for the same workspace
- **THEN** DB unique constraint fails

### Requirement: LLM settings per business
The runtime SHALL use the workspace's `llm_settings` (provider, model, key) and fall back to the platform default row when the workspace has none.

#### Scenario: Business override
- **WHEN** workspace A has provider `gemini`, model `gemini-2.5-flash`
- **THEN** A's runs call the Gemini adapter with that model

#### Scenario: Platform default
- **WHEN** workspace B has no `llm_settings` row
- **THEN** B's runs use the platform default row

#### Scenario: Key never returned
- **WHEN** settings are read via API
- **THEN** response has `has_api_key: true|false`, never the key

### Requirement: Reply pipeline
An inbound customer message SHALL enqueue `agent.reply`; the job SHALL check gates, run the agent and send at most one reply turn per burst.

#### Scenario: Reply sent
- **WHEN** a customer message arrives, all gates pass
- **THEN** within 30 s an AI message (`sender_type=ai`) is sent in the same conversation and an `agent_runs` row has `status=replied`

#### Scenario: Burst batched
- **WHEN** customer sends 3 messages within the debounce window
- **THEN** one run, answering all 3; earlier jobs end `status=superseded`

#### Scenario: Gate blocks
- **WHEN** any gate fails (switch off, outside active hours, agent not live, allowance exceeded, window closed)
- **THEN** no message sent; run `status=skipped`, `skip_reason` set

#### Scenario: LLM failure
- **WHEN** the LLM errors 3 times
- **THEN** run `status=failed`; nothing sent to customer; system note in chat "AI couldn't reply"

#### Scenario: Usage recorded
- **WHEN** a run finishes
- **THEN** `agent_runs` stores provider, model, input/output tokens, latency, tool calls

### Requirement: Compliance guard rails
Every run SHALL include fixed code-level rules: serve only this business's topics, never claim to be human when sincerely asked, always offer a human on request.

#### Scenario: Human requested
- **WHEN** customer asks for a human
- **THEN** agent calls `handover` with reason `customer_requested_human`

#### Scenario: Off-topic request
- **WHEN** customer asks a general question unrelated to the business (e.g. write an essay)
- **THEN** agent declines politely and steers back to the business

### Requirement: Business isolation
Runs SHALL only read config, instructions, products, files and history of their own workspace.

#### Scenario: Cross-business data
- **WHEN** a run for A executes a tool with an id belonging to B
- **THEN** tool returns not found; no B data in prompt or reply

#### Scenario: Other business API
- **WHEN** admin of A calls `GET /api/v1/workspaces/{B}/agent`
- **THEN** `404`

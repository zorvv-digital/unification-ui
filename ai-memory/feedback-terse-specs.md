---
name: feedback-terse-specs
description: OpenSpec specs must be terse (AI agents read them) to save tokens
metadata:
  node_type: memory
  type: feedback
  originSessionId: 8c45fee4-0883-4d83-85a6-68e22f14472b
  modified: 2026-12-20T19:04:00.539Z
---

Write specs (OpenSpec changes, design and tasks) tersely: fragments, bullets, tables and JSON, with no prose or repetition, but keep every fact.

**Why:** The user said on 2026-12-21 that AI agents read the specs, so fewer words saves tokens.
**How to apply:** Applies to every spec file. The rule lives in openspec/config.yaml under context "Style". Related: [[feedback-short-replies]].

**Added 2026-12-23:** every behaviour, rule, timer and limit in a spec must state WHY (one short line). Developers asked the PM "why this timer?"; the spec must answer that itself. The rule is in openspec/config.yaml.

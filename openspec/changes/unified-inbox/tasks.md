# Tasks: unified-inbox

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Incoming

- [x] 1.1 Migration: conversations, messages, attachments, conversation_reads, quick_replies — TBD · 2h · contacts 1.1, meta-channel-connection · uniques, indexes
- [x] 1.2 process_event for text on three channels with hooks to contacts, tagging, AI — TBD · 4h · 1.1, contacts 1.2 · First message, Duplicate, Each channel
- [x] 1.3 Other message types, quotes, phone-app messages, deletes — TBD · 4h · 1.2 · fixture per type
- [x] 1.4 download_media job, using the Storage port from agent-connectors 1.2 — TBD · 3h · 1.2, agent-connectors 1.2 · stored, failed
- [x] 1.5 Status updates, forward only — TBD · 2h · 1.2 · Out of order

## 2. Read

- [x] 2.1 Chat list with all filters, paging, R1 and R4 — TBD · 4h · 1.2 · Each filter, R1 off, R4 off, Other business
- [x] 2.2 Search by name and message text — TBD · 2h · 2.1 · match, no match
- [x] 2.3 Chat details, messages, read state — TBD · 3h · 1.4, 2.1 · Per person unread, Signed link
- [x] 2.4 Waiting badge, mark done, converted — TBD · 3h · 1.2 · Starts, Reply clears, Done, Restarts, Note doesn't clear
- [x] 2.5 Count services for overview — TBD · 2h · 2.4 · each count, Other business

## 3. Send

- [x] 3.1 reply_state function — TBD · 2h · 1.1 · table of all states with fake clock
- [x] 3.2 Send text and quote, send job, window check twice — TBD · 4h · 3.1, meta-channel-connection · Inside window, Day 3 person, Day 3 AI refused, Day 8, Closes in queue
- [x] 3.3 Uploads, image and PDF send — TBD · 3h · 3.2, 1.4 · size, type
- [ ] 3.4 WhatsApp template from the chat — TBD · 2h · 3.2, campaigns · after 24 hours
- [x] 3.5 Failure reason and retry — TBD · 2h · 3.2 · Fails, Retry works
- [x] 3.6 Team-only notes and typing signal — TBD · 2h · 2.3 · Note never sent, typing recorded

## 4. Ownership and quick replies

- [x] 4.1 Claim, assign, release, unassign_all, hide and unhide — TBD · 4h · 2.1 · Claim, Race, No permission, Release, Member removed, Other business
- [x] 4.2 Quick replies API — TBD · 2h · 1.1 · Create, Salesperson, Other business
- [x] 4.3 Live events with R1 — TBD · 2h · 1.2, setup-foundation · receives, R1 off, Other business

## 5. Web

- [ ] 5.1 Inbox layout, list rows, badges, live updates — TBD · 4h · 2.1, 4.3 · row states
- [ ] 5.2 Filters and search — TBD · 3h · 2.1, 2.2 · each filter
- [ ] 5.3 Chat bubbles per platform, media, quote, ticks, notes — TBD · 4h · 2.3 · variants
- [ ] 5.4 Composer: send, files, quote, note, unsent text per chat — TBD · 4h · 3.2, 3.3, 3.6 · Draft kept, failed and retry
- [ ] 5.5 Reply window messages and template picker — TBD · 3h · 3.4, 5.4 · each state
- [ ] 5.6 Header: claim, assign, converted, mark done — TBD · 3h · 4.1, 2.4 · permission states
- [ ] 5.7 AI in chat: switch, triangle, reason, Reply with AI, handover, Resolve — TBD · 4h · 5.6, ai-agent-runtime · each state
- [ ] 5.8 Quick reply picker and settings page — TBD · 3h · 4.2 · insert, edit
- [ ] 5.9 Phone layout, empty and disconnected states — TBD · 3h · 5.1, 5.4 · mobile view
- [ ] 5.10 E2E: customer writes, person claims, replies, marks converted — TBD · 3h · 5.6 · Playwright

## 6. Manual

- [ ] 6.1 Real messages on three channels, save fixtures — TBD · 2h · 3.3 · checklist

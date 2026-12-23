# Tasks: campaigns

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Templates

- [ ] 1.1 Migration: templates, campaigns, campaign_recipients, birthday tables — TBD · 2h · contacts 1.1, unified-inbox · uniques
- [ ] 1.2 Template renderer and validator: variables, examples, fallback, image, button — TBD · 3h · 1.1 · English, Arabic, missing value, second button refused
- [ ] 1.3 Templates API and submit job — TBD · 4h · 1.2, meta-channel-connection · Submit, Not editable, No permission, Other business
- [ ] 1.4 Template status from Meta webhook, reason, fix and resend — TBD · 2h · 1.3 · Approved, Rejected with reason, Resend

## 2. Campaigns

- [ ] 2.1 Draft create and edit, audience count — TBD · 3h · 1.3, tagging 1.3 · Draft, Counts, Foreign tag
- [ ] 2.2 Test send — TBD · 2h · 2.1 · one person only
- [ ] 2.3 Send now, schedule, edit, cancel, duplicate — TBD · 4h · 2.1 · Schedule, Past time, Cancel to draft, Too late, Duplicate
- [ ] 2.4 Start and batch jobs, stop, throttle, Meta limit — TBD · 4h · 2.3 · Only agreed, STOP before start, Stop, Restart sends nobody twice
- [ ] 2.5 Results, recipients, replied, retry failed — TBD · 4h · 2.4 · Totals, Replied, Retry failed only

## 3. Birthday offer

- [ ] 3.1 Birthday offer API and job — TBD · 4h · 2.4 · Birthday today, Once a year, Not agreed, Off, 29 Feb, Salesperson

## 4. Web

- [ ] 4.1 Campaigns screen: tabs, platform selector, list with actions — TBD · 3h · 2.3 · greyed platforms, actions per status
- [ ] 4.2 Template list and editor with live preview — TBD · 4h · 1.4 · status chips, reason, validation
- [ ] 4.3 New campaign, 4 steps — TBD · 4h · 2.2, 2.3 · each step, nobody agreed
- [ ] 4.4 Results page — TBD · 3h · 2.5 · totals, failed list, retry
- [ ] 4.5 Birthday offer tab — TBD · 2h · 3.1 · on, off, count
- [ ] 4.6 E2E: draft, test send, schedule, cancel to draft — TBD · 2h · 4.3 · Playwright
- [ ] 4.7 Real template approval and test send on the test number — TBD · 2h · 1.4, 2.2 · manual checklist

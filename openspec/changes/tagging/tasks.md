# Tasks: tagging

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Backend

- [x] 1.1 Migration and default tags on business creation — TBD · 2h · contacts 1.1 · defaults, uniques
- [x] 1.2 Tags API with limit 50 and admin check — TBD · 3h · 1.1 · Create, Duplicate, Limit, Delete, Salesperson, Other business
- [x] 1.3 Add and remove tags on a contact, blocks, live update — TBD · 2h · 1.2 · Person adds, Person removes AI tag, Re-adds by hand
- [x] 1.4 Classifier job: schema output, threshold, blocks, delay, switch — TBD · 4h · 1.3, ai-agent-runtime 1.3 · Confident, Not confident, Blocked, Burst, Switch off, LLM down. With 20 sample chats; **checking the quality waits for an AI key**

## 2. Web

- [ ] 2.1 Tags page with dialogs and switch — TBD · 3h · 1.2 · messages, read-only
- [ ] 2.2 Tag chips and picker in contact panel, chat and inbox filter — TBD · 3h · 1.3 · AI mark, add, remove
- [ ] 2.3 E2E: customer message gets an AI tag; removed tag stays removed — TBD · 2h · 1.4, 2.2 · Playwright, fake LLM

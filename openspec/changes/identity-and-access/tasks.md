# Tasks: identity-and-access

Format: `owner · hours · depends · tests first`. Owner TBD (PM assigns).

## 1. Backend

- [ ] 1.1 Supabase dev project, Google login, Brevo SMTP, redirect URLs, env names in README — TBD · 2h · setup-foundation · manual signup check
- [ ] 1.2 Migration: users, workspaces, memberships, invites — TBD · 2h · setup-foundation · migration up/down, one-owner unique
- [ ] 1.3 AuthProvider port, Supabase adapter, fake, get_current_user with user upsert — TBD · 4h · 1.2 · valid, expired, forged token; first request
- [ ] 1.4 Create business, GET /me, current-workspace, PATCH business settings — TBD · 4h · 1.3 · Created, Bad name, Double click, Member of two, Switch, Settings
- [ ] 1.5 Permission keys, defaults, get_membership, require_permission — TBD · 3h · 1.4 · Defaults, Admin toggles, Denied, Per business, Other business
- [ ] 1.6 EmailSender port, Brevo adapter, fake, send_invite job — TBD · 3h · setup-foundation · sent, retry, final failure
- [ ] 1.7 Invites: create, resend, cancel, preview, accept — TBD · 4h · 1.5, 1.6 · Invite, Seats full, Accept, Wrong account, Expired, Cancelled
- [ ] 1.8 Members: list, names, permissions, remove, restore, last active — TBD · 4h · 1.5 · Names for the team, Remove, Restore, Owner protected, Other business

## 2. Web

- [ ] 2.1 Supabase client, auth callback, API client with Bearer, useMe, can() — TBD · 3h · 1.4 · landing rules
- [ ] 2.2 /signup and /signup/business — TBD · 4h · 2.1 · all states
- [ ] 2.3 /login, /forgot-password, /reset-password — TBD · 4h · 2.1 · all states
- [ ] 2.4 App shell: switcher, user menu, logout, verify banner — TBD · 3h · 2.1 · switcher, banner
- [ ] 2.5 Business settings page — TBD · 2h · 2.4 · save, validation
- [ ] 2.6 Team page: list, invite, pending invites, permissions, remove, restore — TBD · 4h · 1.7, 1.8, 2.4 · all messages in design
- [ ] 2.7 /invite/{token} page — TBD · 2h · 1.7 · valid, wrong account, expired
- [ ] 2.8 E2E: signup to business; invite to accepted; removed person loses access — TBD · 4h · 2.2, 2.6, 2.7 · Playwright

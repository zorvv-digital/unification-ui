# Decisions log

> Up: [Start here](../README.md) · Related: [Open questions](../open-questions.md), [Docs conventions](../process/docs-conventions.md)

One file per decision.

| # | Decision | Decision status |
|---|---|---|
| [0001](0001-tech-stack.md) | Tech stack: FastAPI, Postgres, Next.js, separate apps, Docker or direct, TDD + CI | confirmed |
| [0002](0002-agent-framework.md) | Agent framework: Agno | confirmed |
| [0003](0003-llm-provider.md) | LLM provider configurable per business, stored in the DB | confirmed |
| [0004](0004-pricing-model.md) | Yearly pricing for now; code checks allowances | confirmed |
| [0005](0005-roles-and-permissions.md) | Roles = permission lists; admin creates sales accounts | confirmed |
| [0006](0006-hosting.md) | Hosting: Render or AWS, chosen at deployment time | confirmed |
| [0007](0007-contact-identity.md) | No contact linking across channels | confirmed |
| [0008](0008-auth-and-database.md) | Supabase Auth (Google + email/password) and Supabase Postgres for now | confirmed |
| [0009](0009-login-and-local-development.md) | Login behaviour and shared cloud Supabase development project | confirmed |
| [0010](0010-email-provider.md) | App emails sent with Brevo (existing account) | confirmed |
| [0011](0011-llm-structured-outputs.md) | JSON from LLMs only via API structured outputs + JSON schema | mixed |
| [0012](0012-v1-speed-and-language.md) | v1 = all discussed features incl. Meta; English UI; AI replies in customer's language | confirmed |

New decision: copy an existing file's format, use the next number and add it here.

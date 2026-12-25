---
title: "Team tasks: how to do each one"
decision: proposed
updated: 2026-12-25
---

# Team tasks: how to do each one

> Up: [Plan](README.md) · Related: [Team: start here](team-start.md), [Screens and their APIs](screens-and-apis.md), [Task sheet](tasks.xlsx)

One card per team task in milestone 1. The number is the ID in the sheet.

## The same for every screen

1. Read the card, then the screen's row in [Screens and their APIs](screens-and-apis.md).
2. Draw or build the look. Show Akshaj (style) and the PM (design) before finishing.
3. Write the tests named in the sheet, column "Tests first". Show them failing, then build.
4. Get data with the ready hook for this screen: `apps/web/README.md` lists them. Example data comes first; you don't have to wait for the real backend.
5. Make all looks: loading, empty, error, not allowed, computer, phone.
6. Take texts from the "Texts" link. Show the backend's own `message` for errors.
7. Try it by hand, open a pull request with screenshots, set the sheet to "In review".

**Done** = tests green, all looks made, works on a phone, a teammate has looked at it.

# Akshaj

Texts: [inbox design](../../openspec/changes/unified-inbox/design.md#screens-and-states). Look: [the old demo](screens-and-apis.md#look-and-feel).

### 01-6.3 Shared style
- **What:** the building blocks everyone uses, so all screens look like one product.
- **Do:** run the old demo. Write down its colours, text sizes and spacing. Set them once in the web app's theme. Then make: button, form field, switch, menu, table, pop-up, confirm box, short message ("Saved"), badge, person picture; and the loading, empty and error looks. Put all of them on one example page.
- **Careful:** start from the shadcn/ui parts already in the project. Don't build from zero.
- **Done when:** Libin and Ahmed can build a screen without inventing a colour or a button.

### 05-5.1 Inbox layout and chat list
- **What:** the main screen: chats on the left, the open chat in the middle, customer details on the right.
- **Do:** build the three parts, then one chat row: channel icon, name, last message, time, unread number, assigned person, "Waiting 12 min". New messages must appear without a refresh: the hook does this.
- **Careful:** count the waiting minutes in the browser from `waiting_since`. Leave out AI signs and tags in milestone 1.
- **Done when:** a test message makes its chat jump to the top by itself.

### 05-5.2 Filters and search
- **What:** find the right chat among thousands.
- **Do:** filters for channel, assigned person, unread, waiting for our reply, WhatsApp 24 hours closed, date; one search box. Show which filters are on, and "Clear".
- **Careful:** the backend filters, not the browser. Wait a moment after typing before searching. No AI, handover or tag filters yet.
- **Done when:** Instagram + unread shows only unread Instagram chats.

### 05-5.3 Messages in a chat
- **What:** the messages, looking like the app the customer uses.
- **Do:** customer left, us right, team notes in another colour with "Only your team sees this". Add ticks, quoted message, picture, file and the other [message types](screens-and-apis.md#answers-to-likely-questions). Older messages load when scrolling up.
- **Careful:** Arabic text: `dir="auto"`. Keep the place on screen when older messages load.
- **Done when:** each message type and each tick has its own look.

### 05-5.4 Write box
- **What:** where the salesperson answers.
- **Do:** text, picture or PDF, quote, team note, send. Show the message at once as "sending", then its real state. Failed → reason + Retry.
- **Careful:** a new `client_id` for each message, so a double click never sends twice. Keep unsent text per person and per chat. A note must look very different from a reply.
- **Done when:** text typed in chat A is still there after opening chat B, and isn't in B.

### 05-5.5 24-hour rule in the chat
- **What:** tells the salesperson if they may still write. Background: [the 24-hour rule](../product/explained.md#the-rule-behind-many-screens-24-hours).
- **Do:** one look for each `reply.state`: `open`, `person_only`, `closed`, `template_only`.
- **Careful:** the backend decides the state; don't calculate it. No "Choose template" button in milestone 1.
- **Done when:** all four states are right with older test messages.

### 05-5.6 Top of the chat
- **What:** who handles this chat, and is it finished.
- **Do:** Claim, assign to someone, release, Mark as converted, Mark done.
- **Careful:** "assign to someone" only with that permission. Two people can claim at once: show "Ahmed just took this chat."
- **Done when:** the buttons are right for the admin, the assigned person and another salesperson.

### 05-5.8 Quick replies
- **What:** saved answers, like "Delivery times".
- **Do:** a list in the write box: click → the text goes in the box. A settings page: add, edit, delete.
- **Careful:** a click never sends. Only the admin sees the settings page.
- **Done when:** the text can still be changed before sending.

### 05-5.9 Inbox on a phone, empty and disconnected
- **What:** salespeople often use only a phone.
- **Do:** one part at a time: list → chat → details, with Back. Empty inbox text. "Instagram is disconnected" with the write box off.
- **Careful:** the keyboard must not cover the write box.
- **Done when:** a whole conversation can be handled on a real phone.

# Libin

### 04-2.1 Contacts page
- **What:** the list of all customers. Texts for 2.1 to 2.4: [contacts design](../../openspec/changes/contacts/design.md#screens-and-states).
- **Do:** table: name, channel, phone, last message. Search, channel filter, "+ New contact", Export (with permission).
- **Careful:** no phone for Instagram and Messenger: Meta doesn't give it. Phone can arrive hidden (masked): show it as it comes. No tags yet.
- **Done when:** empty, many contacts and no search result all look right.

### 04-2.2 Contact details
- **What:** everything we know about one customer. Also used on the right side of the inbox.
- **Do:** name, channel, phone, birthday, custom fields, "Agreed to offers" (WhatsApp only), Open chat, Delete.
- **Careful:** build it as one piece that both screens use. "Delete" only hides: the confirm text says so. "+ add field" is only for the admin.
- **Done when:** it works on the contacts page and Akshaj can put it in the inbox.

### 04-2.3 New contact
- **What:** add a WhatsApp customer by hand.
- **Do:** name, number, "This person agreed to receive offers", Save.
- **Careful:** the number already exists → "This number is already saved as Sara." + Open. No "Send template" button yet.
- **Done when:** a wrong number, an existing number and a good number each show the right message.

### 04-2.4 Contact fields
- **What:** the admin decides which extra facts to keep, like "City".
- **Do:** list, add, rename, delete, "3 of 10 used".
- **Careful:** the delete confirm shows how many contacts lose the value (`contacts_with_value`).
- **Done when:** the 11th field shows the limit message.

### 07-2.1 Knowledge menu
- **What:** one place with four tabs: Products, Files, Instructions, Offers. Texts for all Knowledge tasks: [knowledge design](../../openspec/changes/agent-connectors/design.md#screens-and-states).
- **Do:** the page with tabs; each tab has its own address.
- **Careful:** everyone may look. Without "Edit knowledge" (Offers: "Edit offers") hide all edit buttons.
- **Done when:** a salesperson without permission sees everything and can change nothing.

### 07-2.2 Products
- **What:** what the shop sells. Later the AI answers from this list.
- **Do:** table and form: picture, name, price, category, description, on/off. Search.
- **Careful:** price can be empty. Off = the AI won't mention it.
- **Done when:** add, edit, switch off and delete work with clear messages.

### 07-2.3 Import products from a CSV
- **What:** add many products at once.
- **Do:** three steps: download the template → upload → result: "180 products added, 17 updated, 3 rows skipped", with the reason for each skipped row.
- **Careful:** it takes a while: show it's working. Too many products: the backend refuses the whole file; show its message.
- **Done when:** a good file, a file with mistakes and a wrong file each end clearly.

### 07-2.4 Files
- **What:** price lists and brochures the AI may send later.
- **Do:** list, upload, rename by clicking the name (Enter saves, Esc cancels), delete.
- **Careful:** PDF up to 25 MB, JPG/PNG up to 5 MB. Say the real size in the message.
- **Done when:** rename works without a pop-up.

### 07-2.5 Instructions
- **What:** notes from the shop to the AI, like "If they ask about paying monthly, send emi.pdf".
- **Do:** list; editor with name, description, text.
- **Careful:** show the hint: "The AI reads the description to decide when to open this."
- **Done when:** a long text is comfortable to write and read.

### 07-2.6 Offers
- **What:** discounts the AI may promise. It never promises anything that isn't here.
- **Do:** list with status; form: title, description, % or AED, start and end date, conditions, all products or chosen ones, on/off.
- **Careful:** the backend gives the status (`active`, `scheduled`, `expired`, `off`). End before start → error on the field.
- **Done when:** each status has its own look.

### 14-2.1 Our admin panel
- **What:** only for us (Verde and Zorvv): all shops in one table. Texts: [admin design](../../openspec/changes/platform-admin/design.md#screens-and-states).
- **Do:** table, search, "Change limits" pop-up, Block / Unblock with confirm.
- **Careful:** no link to customer chats anywhere. Others see "not found".
- **Done when:** a limit change and a block both show the right message.

### 14-2.2 Blocked page
- **What:** what a blocked shop's team sees.
- **Do:** one full page: "Your account is blocked. Contact us."
- **Careful:** it replaces every page of that shop. The person can still switch to another shop and log out.
- **Done when:** it shows on every address of the blocked shop.

# Ahmed

Texts for 2.2 to 2.7: [login and team design](../../openspec/changes/identity-and-access/design.md#screens-and-states).

### 02-1.1 Accounts and keys
- **What:** the outside services we need: Supabase, Google login, Brevo.
- **Do:** follow [Accounts and keys](../process/accounts-and-keys.md) from top to bottom.
- **Careful:** never send a key in a chat.
- **Done when:** the checklist at the end of that page is ticked. The last checks wait for Duet's login.

### 02-2.2 Signup
- **What:** a shop owner creates an account and the shop.
- **Do:** `/signup`: Google, or name, business name, email, password, Terms. `/signup/business`: only the business name and Terms, for new Google users.
- **Careful:** use Duet's login functions; don't call Supabase yourself. Email already used → "Log in" link.
- **Done when:** both ways end in the empty inbox.

### 02-2.3 Login and password reset
- **What:** come back in.
- **Do:** `/login`, `/forgot-password`, `/reset-password`.
- **Careful:** wrong login → always "Email or password is incorrect." Don't say which one.
- **Done when:** after login the last used shop opens.

### 02-2.4 Frame of the app
- **What:** what stays around every page.
- **Do:** main menu, shop switcher, user menu with Log out, banner "Verify your email. Resend".
- **Careful:** use Akshaj's menu. Only the [milestone 1 menu items](screens-and-apis.md#answers-to-likely-questions).
- **Done when:** switching shops changes everything on the page.

### 02-2.5 Business settings
- **What:** shop name and timezone. Only for the admin.
- **Do:** two fields and Save. Timezone: a list with search, Dubai first.
- **Careful:** nothing else on this page.
- **Done when:** the new name shows in the switcher at once.

### 02-2.6 Team page
- **What:** the admin invites salespeople and decides what each may do.
- **Do:** "5 of 20", people, Invite pop-up, waiting invites (Resend, Cancel), permission switches per person, Remove, removed people with Restore.
- **Careful:** the Remove confirm shows how many chats lose their person (`assigned_chats`). The admin can't be removed. Show only the [permissions of milestone 1](screens-and-apis.md#answers-to-likely-questions).
- **Done when:** every message in the design appears in the right case.

### 02-2.7 Invitation page
- **What:** what a salesperson sees after opening the email link.
- **Do:** the shop's name and one button: "Sign in with Google".
- **Careful:** three cases: right account, wrong account (name both emails), link no longer valid.
- **Done when:** the right account lands in the shop's inbox.

### 11-1.4 Limit messages
- **What:** the message when a shop reaches a limit, like 20 people.
- **Do:** one shared piece that shows the backend's `message`; all screens use it.
- **Careful:** never write the number yourself: it differs per shop.
- **Done when:** it's used on the team, products, files, instructions and contact fields screens.

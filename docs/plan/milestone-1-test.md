---
title: Milestone 1 test checklist
decision: proposed
dev: not-started
updated: 2026-12-25
---

# Milestone 1: what to test and how

> Up: [Plan](README.md) · Related: [Milestone 1 build plan](milestone-1.md)

For the person testing the app by hand. You don't need to read the code.

## Before you start

1. Get the app running: follow `apps/api/README.md` and `apps/web/README.md` (they exist once the build is done).
2. WhatsApp, Instagram and Messenger aren't connected yet. You add **test customer messages** with a command; the README shows it. You first create test channels for each business with another command from the README. The message command can also add a message with an older date, which you need for the 24-hour tests.
3. Create these test users and businesses:

| Name | Who |
|---|---|
| **Business A** "Test Perfumes" | Owner: Omar. Salespeople: Sara and Ali |
| **Business B** "Test Phones" | Owner: Bilal. Nobody from business A |

4. Use two browsers (or one normal and one private window), so two people can be logged in at the same time.

## How to report a problem

Write one entry per problem:

> **Test:** I4 · **Did:** Sara and Ali pressed Claim together · **Expected:** one gets it · **Got:** both see their own name · **Device:** Chrome, laptop · **Screenshot:** attached

Mark each test **OK**, **Problem** or **Couldn't test** (say why). A wrong or missing message on screen is also a problem.

**Report at once, don't wait for the end:** anyone seeing another business's data, or anyone doing something they have no permission for.

## 1. Quick check (do this first, about 10 minutes)

If any of these fails, stop and report it. The other tests depend on them.

| # | Do this | Should happen |
|---|---|---|
| Q1 | Create a new account and business | You are inside the app as the owner |
| Q2 | Invite Sara and accept the invite as Sara | Sara is in the team list |
| Q3 | Add a test WhatsApp message from a new customer | The chat appears in the inbox **without refreshing** |
| Q4 | As Sara, claim the chat and send a reply | The reply shows in the chat, and Omar sees that Sara has the chat |
| Q5 | Log out and log in again | You are back in the same business |

## 2. Login and team

| # | Do this | Should happen |
|---|---|---|
| L1 | Sign up with a 7-character password | An error says at least 8 are needed. No account is created |
| L2 | Log in with a wrong password | "Email or password is incorrect." |
| L3 | Press "Create business" twice quickly | Only one business exists |
| L4 | Look at the permissions of a new salesperson | On: see old chats, reply to customers, see phone numbers. Everything else is off |
| L5 | Turn on "Export contacts" for Sara while Sara is logged in | Sara can export without logging in again. Ali still can't |
| L6 | Accept Sara's invite with a different account | A message names both emails. That person does not join |
| L7 | Cancel an invite, then open its link | "This invitation is no longer valid. Ask your admin for a new one." |
| L8 | Resend an invite, then open the old link | The old link doesn't work. The new one does |
| L9 | Give Ali 2 chats, then remove Ali | The question says 2 chats will become unassigned. After it, Ali can't open the business |
| L10 | Restore Ali | Ali is back with the same permissions. The 2 chats stay unassigned |
| L11 | Try to remove the owner | Not possible |
| L12 | Add one person to both businesses and switch between them | Each business shows only its own chats and contacts |

## 3. Contacts

| # | Do this | Should happen |
|---|---|---|
| C1 | Add a test message from a new Instagram customer | One new contact, with an empty phone number |
| C2 | Add another message from the same customer | No second contact |
| C3 | Search for part of a name, for example "Sar" | Sara is found |
| C4 | Add a contact with the number "123" | "Enter a valid number, for example 050 123 4567." |
| C5 | Add a contact with a number that already exists | The message names the existing contact |
| C6 | Turn off "See customer phone numbers" for Ali | Ali sees hidden numbers **everywhere**: contacts, inbox and exported file |
| C7 | Delete a contact, then add a new test message from that customer | The contact and the old chat come back |
| C8 | As Sara, without "Delete contacts", try to delete | Not possible |
| C9 | Add 10 custom fields, then try an 11th | "You've reached 10 fields. Delete one to add another." |
| C10 | Rename a field that has values | The values are still there |
| C11 | Set "Agreed to offers" to Yes, then add the customer message "stop" | It changes to No |
| C12 | Set it to Yes, then add "I'll stop by the shop" | It stays Yes |

## 4. Inbox

| # | Do this | Should happen |
|---|---|---|
| I1 | Add one test message on each of the three channels | Three chats, each with the right channel icon |
| I2 | Choose the filters Instagram and unread together | Only unread Instagram chats |
| I3 | Search for a word from inside a message | That chat is found |
| I4 | Sara and Ali press Claim on the same chat at the same moment | One gets it. The other sees who took it |
| I5 | As Sara, without permission, try to assign a chat to Ali | Not possible |
| I6 | Leave a customer message unanswered for a few minutes | "Waiting … min" shows |
| I7 | Add a team note to that chat | The note is marked "Only your team sees this". The waiting badge **stays** |
| I8 | Reply to the customer | The waiting badge disappears |
| I9 | Type in chat A without sending, open chat B, go back to A | Your text is still in A and not in B |
| I10 | Send an image and a PDF | Both show in the chat |
| I11 | Pick a quick reply | Its text goes into the text box. You can still change it before sending |
| I12 | Turn off "Reply to customers" for Ali | Ali can read but can't send |
| I13 | Turn off "See old chats" for Ali | Ali doesn't see chats from before joining |
| I14 | Mark a chat as converted | The chat shows it |

**The time limits (Meta's rules).** Use test messages with an older date.

| # | Customer's last message | Should happen |
|---|---|---|
| T1 | WhatsApp, 2 hours ago | You can write normally |
| T2 | WhatsApp, 2 days ago | "24 hours passed. WhatsApp allows only an approved template now." You can't send normal text |
| T3 | Instagram, 2 days ago | You can still reply. The chat shows how many days are left |
| T4 | Messenger, 8 days ago | "7 days passed. You can reply when … messages again." The text box is off |
| T5 | Any of T2 to T4, then add a new customer message now | You can write normally again |

## 5. Products, files, instructions and offers

| # | Do this | Should happen |
|---|---|---|
| P1 | Import a CSV with good rows and a few wrong prices | Good rows are saved. Each wrong row is listed with the reason |
| P2 | Upload an Excel file as the CSV | Nothing is saved. The message says to use the template |
| P3 | Upload an image larger than 5 MB | The message names the size and the limit |
| P4 | Rename a program file to `.pdf` and upload it | Refused |
| P5 | Click a file name, type a new one, press Enter. Repeat and press Esc | Enter saves it. Esc keeps the old name |
| P6 | Make an offer whose end date is before its start date | "The end date must be after the start date." |
| P7 | Open this area as Sara, without "Edit knowledge" | Sara can read but sees no edit buttons |
| P8 | Give Sara "Edit knowledge" but not "Edit offers" | Sara can change products but not offers |

## 6. Limits and our admin panel

| # | Do this | Should happen |
|---|---|---|
| A1 | Open `/admin` as Omar, a normal owner | Page not found |
| A2 | Open `/admin` as a platform admin | Both businesses are listed. No customer chats are visible anywhere |
| A3 | Set business A's member limit to its current number, then invite one more | A clear limit message with that number |
| A4 | Raise A's limit by one and invite again | It works at once. B's limit is unchanged |
| A5 | Block business A | Everyone in A sees "Your account is blocked. Contact us." B works normally |
| A6 | While A is blocked, add a test customer message to A. Then unblock | The message is there. Nothing was deleted |

## 7. Can anyone see another business's data?

The most important part. Do every test as Bilal from business B.

| # | Do this | Should happen |
|---|---|---|
| S1 | As Omar, copy the address of a chat in A. Open it as Bilal | Not found |
| S2 | Do the same with a contact, a product, the team page and the settings page | Not found, every time |
| S3 | Keep Bilal's inbox open and add a test message to A | Nothing changes for Bilal |
| S4 | As Bilal, search for a customer name that exists only in A | No result |

## 8. Look and feel

Check on a laptop **and** a phone.

| # | Check |
|---|---|
| V1 | On a phone, the inbox shows one thing at a time: list, chat or contact. Nothing is cut off |
| V2 | Every button does something, and shows that it is working while you wait |
| V3 | After every action you see a clear success or error message in simple words |
| V4 | Empty pages explain what to do next |
| V5 | Turn the internet off and on again. "Reconnecting…" shows, then new messages appear without refreshing |

## 9. After the real accounts are connected

These can't be tested with the test logins.

| # | Do this | Should happen |
|---|---|---|
| R1 | Sign up with Google | It asks for the business name, then opens the app |
| R2 | Sign up with email, then use Google with the same email | The same account opens |
| R3 | Invite a real email address | The email arrives, and its link works |
| R4 | Use "Forgot password?" | The email arrives, and the new password works |
| R5 | Log out on the phone | The laptop stays logged in |

## Not in milestone 1

Don't report these as missing: real WhatsApp, Instagram and Messenger messages, AI replies, playground, tags, campaigns, WhatsApp templates, overview page and alerts.

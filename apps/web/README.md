# Web app (`apps/web`)

Next.js. It shows what the backend (`apps/api`) sends and decides nothing important by itself.

## Run it

**Everything in Docker** (from the main folder): `docker compose up --build`, then open http://localhost:3000.

**Directly**, when you work on screens. You need Node 24, and the backend running ([how](../api/README.md)):

```bash
cd apps/web
cp .env.example .env.local         # first time only
npm install
npm run dev                        # http://localhost:3000
```

## Test it

```bash
npm test                           # component tests
npm run lint
npm run typecheck
npx playwright install chromium    # first time only
npm run e2e                        # in a real browser; needs the whole app running
```

## Where things go

| Folder | What | Who |
|---|---|---|
| `src/app/` | pages | team |
| `src/components/` | pieces of screens; `ui/` holds the shadcn/ui ones (`npx shadcn add button`) | team |
| `src/lib/api/` | typed calls to the backend, one hook per call | Duet |
| `src/lib/realtime/` | live updates | Duet |

## Building a screen

Every call to the backend has a ready hook. Never call an address by hand and never invent a field. What each screen shows: [Screens and their APIs](../../docs/plan/screens-and-apis.md).

**Until a feature is finished, its hooks return example data.** Your screen code doesn't change when the real data comes. Any id works as `{wid}` until then; `useMe()` gives two example businesses.

```tsx
"use client";

function Contacts({ wid }: { wid: string }) {
  const [q, setQ] = useState("");
  const contacts = useContacts(wid, { q });
  const add = useAddContact(wid);

  if (contacts.loading) return <Loading />;
  if (contacts.error) return <ErrorText>{contacts.error.message}</ErrorText>;
  if (contacts.items.length === 0) return <Empty />;
  // contacts.items, contacts.hasMore, contacts.loadMore()

  async function save(name: string, phone: string) {
    const result = await add.run({ name, phone, agreed_to_offers: false });
    if (result.ok) return; // the list is already loaded again
    // result.error.message   the text to show
    // result.error.fields    a text per form field
    // result.error.code      for example "contact_exists"
    // result.error.details   the rest, for example { contact_id: "…" }
  }
}
```

| Kind | Gives |
|---|---|
| One thing (`useTeam`) | `data`, `loading`, `error`, `reload()` |
| A list (`useContacts`) | `items`, `loading`, `error`, `hasMore`, `loadMore()`, `loadingMore`, `reload()` |
| Something a person does (`useAddContact`) | `run(…)`, `loading`, `error` |

### Hooks per screen

| Screen | Shows | Does |
|---|---|---|
| Every page | `useMe`, `useWorkspaceGate(wid)`, `useWorkspace(wid)`, `can(workspace, "contacts.export")` | |
| Top bar | `useMe` | `useSwitchWorkspace`, `useLogOut`, `useResendVerification`; `<ConnectionBadge workspaceId>` |
| `/signup` | | `useSignUp`, `useContinueWithGoogle`, then `useCreateWorkspace` |
| `/signup/business` | | `useCreateWorkspace` |
| `/login` | | `useLogIn`, `useContinueWithGoogle` |
| `/forgot-password`, `/reset-password` | | `useSendResetEmail`, `useSetNewPassword` |
| `/invite/{token}` | `useInvitePreview` | `useContinueWithGoogle`, `useAcceptInvite` |
| Settings: Business | `useWorkspace` | `useChangeWorkspace` |
| Settings: Team | `useTeam` | `useInvite`, `useResendInvite`, `useCancelInvite`, `useChangePermissions`, `useRemoveMember`, `useRestoreMember` |
| Settings: Contact fields | `useContactFields` | `useAddContactField`, `useChangeContactField`, `useDeleteContactField` |
| Settings: Quick replies | `useQuickReplies` | `useAddQuickReply`, `useChangeQuickReply`, `useDeleteQuickReply` |
| Inbox: chat list | `useConversations(wid, filters)`, `useMemberNames` | |
| Inbox: chat | `useConversation`, `useMessages`, `useQuickReplies` | `useMarkRead`, `useSendMessage`, `useUpload`, `useRetryMessage`, `useAddNote`, `useTyping`, `useDraft` (unsent text) |
| Inbox: top of the chat | `useConversation`, `useMemberNames` | `useClaim`, `useAssign`, `useRelease`, `useSetConverted`, `useMarkDone` |
| Inbox: AI (milestone 3) | `useConversation` → `ai`; for the admin `useAiFailures` | `useSwitchChatAi`, `useDraftReply`, `useResolveHandover`, `useRetryAiFailures` |
| Settings: AI controls (milestone 3) | `useAiControls` | `useChangeAiControls`, `useSwitchPlatformAi` |
| Tags (milestone 3), and the tag chips in contacts and inbox | `useTags`; `tags` of a contact or chat | `useAddTag`, `useChangeTag`, `useDeleteTag`, `useSwitchAutoTagging`, `useTagContact`, `useUntagContact` |
| Playground (milestone 3) | `usePlaygroundChat`, `useAgentVersions` | `useAskAgent`, `useReportReply`, `useNewPlaygroundChat`, `useSaveVersion`, `useRevertVersion` |
| Contacts, and customer details in the inbox | `useContacts`, `useContact`, `useContactFields` | `useAddContact`, `useChangeContact`, `useDeleteContact`, `useExportContacts` |
| Knowledge: Products | `useProducts`, `useProductImport` | `useAddProduct`, `useChangeProduct`, `useSetProductImage`, `useDeleteProduct`, `useImportTemplate`, `useImportProducts` |
| Knowledge: Files | `useFiles` | `useUploadFile`, `useRenameFile`, `useDeleteFile` |
| Knowledge: Instructions | `useInstructions` | `useAddInstruction`, `useChangeInstruction`, `useDeleteInstruction` |
| Knowledge: Offers | `useOffers`, `useProducts` | `useAddOffer`, `useChangeOffer`, `useDeleteOffer` |
| Settings: Channels (milestone 2) | `useChannels`, `useConnectConfig` | `useConnectWhatsApp`, `useStartInstagram`, `useMessengerPages`, `useConnectMessenger`, `useDisconnectChannel` |
| `/admin` | `useAdminWorkspaces`, `useLimits` | `useBlock`, `useUnblock`, `useChangeLimits` |

They are in `src/lib/api/<feature>.ts`; the login ones in `src/lib/auth/hooks.ts`.

**Layout of `/w/{wid}`:** `useWorkspaceGate(wid)` sends people who are logged out or not in this business to the right page, and says when the business is blocked. After a login: `router.push(homePath(me))`.

**Logging in while the login screens aren't there yet:** open http://localhost:8000/api/v1/local-login/as?email=omar@example.com, then make a business with `useCreateWorkspace`. More about the test login: [backend guide](../api/README.md#test-login-and-test-emails).

**Data to build with:** `uv run python -m app.dev demo` (in `apps/api`) makes a shop with a team, chats, contacts and products, and prints the links to open it as the admin or a salesperson. Two more commands play a customer, also for old chats and failed messages: [test customers](../api/README.md#test-customers).

**Connecting channels without a Meta account:** with the test channels (the default) every code works, so don't open Meta's window: send any `code`, for example `"test"`. The same code is the same account again. `useStartInstagram` gives an address that comes straight back to `/w/{wid}/settings/channels?connected=instagram`.

## Types from the backend

`src/lib/api/schema.d.ts` is generated, never edited. After a change in the backend, with the backend running: `npm run gen:api`. CI fails when it doesn't match.

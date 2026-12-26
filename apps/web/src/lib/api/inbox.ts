"use client";

import { useCallback, useSyncExternalStore } from "react";

import { api, data, fileForm, type Schemas } from "./client";
import { useAction, useList, useQuery } from "./query";

export type Conversation = Schemas["Conversation"];
export type Message = Schemas["Message"];
export type QuickReply = Schemas["QuickReply"];
export type ConversationFilters = {
  channel?: Conversation["channel"];
  /** Member id */
  assigned?: string;
  unread?: boolean;
  waiting?: boolean;
  /** The AI asked for a person. */
  handed_over?: boolean;
  /** The AI replies there, or not (`ai.effective`). */
  ai?: "on" | "off";
  tag_id?: string;
  wa_closed?: boolean;
  /** Days, for example "2026-12-24" */
  from?: string;
  to?: string;
  q?: string;
};

const base = (wid: string) => `/api/v1/workspaces/${wid}`;
const chats = (wid: string) => `${base(wid)}/conversations`;
const quickReplies = (wid: string) => `${base(wid)}/quick-replies`;

export function useConversations(wid: string, filters: ConversationFilters = {}) {
  return useList(`${chats(wid)}?${JSON.stringify(filters)}`, (cursor) =>
    data(
      api.GET("/api/v1/workspaces/{wid}/conversations", {
        params: { path: { wid }, query: { ...filters, cursor } },
      }),
    ),
  );
}

export function useConversation(wid: string, conversation_id: string | null) {
  return useQuery(conversation_id && `${chats(wid)}/${conversation_id}`, () =>
    data(
      api.GET("/api/v1/workspaces/{wid}/conversations/{conversation_id}", {
        params: { path: { wid, conversation_id: conversation_id! } },
      }),
    ),
  );
}

/** Newest first. `loadMore` = older ones, when the person scrolls up. */
export function useMessages(wid: string, conversation_id: string | null) {
  return useList(conversation_id && `${chats(wid)}/${conversation_id}/messages`, (before) =>
    data(
      api.GET("/api/v1/workspaces/{wid}/conversations/{conversation_id}/messages", {
        params: { path: { wid, conversation_id: conversation_id! }, query: { before } },
      }),
    ),
  );
}

export function useMarkRead(wid: string) {
  return useAction(
    (conversation_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/read", {
          params: { path: { wid, conversation_id } },
        }),
      ),
    [chats(wid)],
  );
}

/** Make `client_id` once per message (`crypto.randomUUID()`), so a double click sends one. */
export function useSendMessage(wid: string, conversation_id: string) {
  return useAction(
    (body: Schemas["NewMessage"]) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/messages", {
          params: { path: { wid, conversation_id } },
          body,
        }),
      ),
    [chats(wid)],
  );
}

/** Upload first, then send the message with the `upload_id`. */
export function useUpload(wid: string) {
  return useAction((file: File) =>
    data(
      api.POST("/api/v1/workspaces/{wid}/uploads", {
        params: { path: { wid } },
        ...fileForm(file),
      }),
    ),
  );
}

export function useRetryMessage(wid: string) {
  return useAction(
    (message_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/messages/{message_id}/retry", {
          params: { path: { wid, message_id } },
        }),
      ),
    [chats(wid)],
  );
}

export function useAddNote(wid: string, conversation_id: string) {
  return useAction(
    (text: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/notes", {
          params: { path: { wid, conversation_id } },
          body: { text },
        }),
      ),
    [chats(wid)],
  );
}

/** Tells the backend that a person is typing. Call it at most every few seconds. */
export function useTyping(wid: string, conversation_id: string) {
  return useAction(() =>
    data(
      api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/typing", {
        params: { path: { wid, conversation_id } },
      }),
    ),
  );
}

export function useMarkDone(wid: string) {
  return useAction(
    (conversation_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/waiting/done", {
          params: { path: { wid, conversation_id } },
        }),
      ),
    [chats(wid)],
  );
}

export function useSetConverted(wid: string) {
  return useAction(
    ({ conversation_id, converted }: { conversation_id: string; converted: boolean }) =>
      data(
        api.PUT("/api/v1/workspaces/{wid}/conversations/{conversation_id}/converted", {
          params: { path: { wid, conversation_id } },
          body: { converted },
        }),
      ),
    [chats(wid)],
  );
}

/** `409 already_assigned`: show `error.message` ("Ahmed just took this chat."). */
export function useClaim(wid: string) {
  return useAction(
    (conversation_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/claim", {
          params: { path: { wid, conversation_id } },
        }),
      ),
    [chats(wid)],
  );
}

export function useAssign(wid: string) {
  return useAction(
    ({ conversation_id, member_id }: { conversation_id: string; member_id: string }) =>
      data(
        api.PUT("/api/v1/workspaces/{wid}/conversations/{conversation_id}/assignee", {
          params: { path: { wid, conversation_id } },
          body: { member_id },
        }),
      ),
    [chats(wid)],
  );
}

export function useRelease(wid: string) {
  return useAction(
    (conversation_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/conversations/{conversation_id}/assignee", {
          params: { path: { wid, conversation_id } },
        }),
      ),
    [chats(wid)],
  );
}

export function useQuickReplies(wid: string) {
  return useQuery(quickReplies(wid), async () => {
    const path = "/api/v1/workspaces/{wid}/quick-replies";
    return (await data(api.GET(path, { params: { path: { wid } } }))).items;
  });
}

export function useAddQuickReply(wid: string) {
  return useAction(
    (body: Schemas["NewQuickReply"]) =>
      data(api.POST("/api/v1/workspaces/{wid}/quick-replies", { params: { path: { wid } }, body })),
    [quickReplies(wid)],
  );
}

export function useChangeQuickReply(wid: string) {
  return useAction(
    ({ quick_reply_id, ...body }: Schemas["QuickReplyChange"] & { quick_reply_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/quick-replies/{quick_reply_id}", {
          params: { path: { wid, quick_reply_id } },
          body,
        }),
      ),
    [quickReplies(wid)],
  );
}

export function useDeleteQuickReply(wid: string) {
  return useAction(
    (quick_reply_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/quick-replies/{quick_reply_id}", {
          params: { path: { wid, quick_reply_id } },
        }),
      ),
    [quickReplies(wid)],
  );
}

const DRAFT_CHANGED = "draft-changed";

/** Text that isn't sent yet: `const [text, setText] = useDraft(me.user.id, conversationId)`. */
export function useDraft(user_id: string, conversation_id: string) {
  const key = `draft:${user_id}:${conversation_id}`;
  const text = useSyncExternalStore(
    subscribeToDrafts,
    () => localStorage.getItem(key) ?? "",
    () => "",
  );
  const setText = useCallback(
    (next: string) => {
      if (next) localStorage.setItem(key, next);
      else localStorage.removeItem(key);
      window.dispatchEvent(new Event(DRAFT_CHANGED));
    },
    [key],
  );
  return [text, setText] as const;
}

function subscribeToDrafts(listener: () => void) {
  window.addEventListener(DRAFT_CHANGED, listener);
  return () => window.removeEventListener(DRAFT_CHANGED, listener);
}

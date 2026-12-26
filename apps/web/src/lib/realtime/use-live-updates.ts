"use client";

import { useEffect, useState } from "react";

import { refresh } from "@/lib/api/query";

import { type LiveStatus, openEvents } from "./events";

/** Keeps the data on screen up to date for one business. Use it once, in the app shell. */
export function useLiveUpdates(workspaceId: string): LiveStatus {
  const [status, setStatus] = useState<LiveStatus>("reconnecting");

  useEffect(
    () =>
      openEvents({
        workspaceId,
        onStatus: setStatus,
        onEvent: ({ type }) => {
          const base = `/api/v1/workspaces/${workspaceId}/`;
          // Events hold ids only: load again what is on screen. A contact shows its last message,
          // the tags page counts contacts, and a reply can be the answer to a chat that the AI couldn't answer.
          const isChat = type.startsWith("message.") || type.startsWith("conversation.");
          const parts = isChat ? ["conversations", "contacts", "tags", "ai-failures"] : [""];
          for (const part of parts) void refresh(base + part);
        },
        onReconnect: () => void refresh(),
        onRefused: () => void refresh("/api/v1/me"),
      }),
    [workspaceId],
  );

  return status;
}

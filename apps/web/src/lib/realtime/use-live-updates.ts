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
        // Events hold ids only. The features replace this with the calls that each event changes.
        onEvent: () => void refresh(`/api/v1/workspaces/${workspaceId}/`),
        onReconnect: () => void refresh(),
        onRefused: () => void refresh("/api/v1/me"),
      }),
    [workspaceId],
  );

  return status;
}

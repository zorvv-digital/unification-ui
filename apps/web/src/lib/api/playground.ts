"use client";

import { api, data, type Schemas } from "./client";
import { useAction, useList } from "./query";

export type PlaygroundMessage = Schemas["PlaygroundMessage"];
export type AgentVersion = Schemas["AgentVersion"];

const messages = (wid: string) => `/api/v1/workspaces/${wid}/playground/messages`;
const versions = (wid: string) => `/api/v1/workspaces/${wid}/playground/versions`;

/** The person's own chat with the agent. Newest first; `loadMore` = older ones. */
export function usePlaygroundChat(wid: string) {
  return useList(messages(wid), (cursor) =>
    data(
      api.GET("/api/v1/workspaces/{wid}/playground/messages", {
        params: { path: { wid }, query: { cursor } },
      }),
    ),
  );
}

/**
 * The chat then holds the question and the answer. It takes some seconds: show the text and
 * `loading`. After an error nothing was kept: leave the text in the write box.
 */
export function useAskAgent(wid: string) {
  return useAction(
    (text: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/playground/messages", {
          params: { path: { wid } },
          body: { text },
        }),
      ),
    [messages(wid)],
  );
}

/** "New chat" */
export function useNewPlaygroundChat(wid: string) {
  return useAction(
    () =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/playground/messages", { params: { path: { wid } } }),
      ),
    [messages(wid)],
  );
}

/** Newest first. The live AI uses the one with `current`. */
export function useAgentVersions(wid: string) {
  return useList(versions(wid), (cursor) =>
    data(
      api.GET("/api/v1/workspaces/{wid}/playground/versions", {
        params: { path: { wid }, query: { cursor } },
      }),
    ),
  );
}

/** "Save this version". The name may be left out. */
export function useSaveVersion(wid: string) {
  return useAction(
    ({ version_id, name }: { version_id: string; name?: string }) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/playground/versions/{version_id}/save", {
          params: { path: { wid, version_id } },
          body: { name },
        }),
      ),
    [versions(wid)],
  );
}

/** The old text becomes a new version, and the live AI uses it at once: ask first. */
export function useRevertVersion(wid: string) {
  return useAction(
    (version_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/playground/versions/{version_id}/revert", {
          params: { path: { wid, version_id } },
        }),
      ),
    [versions(wid)],
  );
}

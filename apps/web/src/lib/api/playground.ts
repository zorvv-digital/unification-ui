"use client";

import { api, data, type Schemas } from "./client";
import { useAction, useList } from "./query";

export type PlaygroundMessage = Schemas["PlaygroundMessage"];
export type AgentUpdate = Schemas["AgentUpdate"];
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

/**
 * Report on an answer of the agent. `result.data.summary` is the text to show. The live AI is
 * already changed; `changed_sections` empty = nothing changed, and the summary says why.
 * "Undo": `useRevertVersion` with `undo_version_id`. It takes some seconds.
 */
export function useReportReply(wid: string) {
  return useAction(
    ({ reply_id, feedback }: { reply_id: string; feedback: string }) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/playground/messages/{reply_id}/report", {
          params: { path: { wid, reply_id } },
          body: { feedback },
        }),
      ),
    [messages(wid), versions(wid)],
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
    [versions(wid), messages(wid)], // the chat shows "Undo" only for the live version
  );
}

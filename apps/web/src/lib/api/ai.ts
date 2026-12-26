"use client";

import { api, data, type Schemas } from "./client";
import { useAction, useQuery } from "./query";

export type AiControls = Schemas["AiControls"];
export type AiControlsChange = Schemas["AiControlsChange"];

const base = (wid: string) => `/api/v1/workspaces/${wid}`;
const controls = (wid: string) => `${base(wid)}/ai-controls`;
const chats = (wid: string) => `${base(wid)}/conversations`;
const failures = (wid: string) => `${base(wid)}/ai-failures`;
/** Every chat shows whether the AI is on there. */
const changed = (wid: string) => [controls(wid), chats(wid)];

/** Everyone may look; only the admin changes them. */
export function useAiControls(wid: string) {
  return useQuery(controls(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/ai-controls", { params: { path: { wid } } })),
  );
}

/** Send only what changes. `409 agent_not_ready`: show `error.message`. */
export function useChangeAiControls(wid: string) {
  return useAction(
    (body: AiControlsChange) =>
      data(api.PATCH("/api/v1/workspaces/{wid}/ai-controls", { params: { path: { wid } }, body })),
    changed(wid),
  );
}

export function useSwitchPlatformAi(wid: string) {
  return useAction(
    ({ platform, enabled }: { platform: keyof AiControls["platforms"]; enabled: boolean }) =>
      data(
        api.PUT("/api/v1/workspaces/{wid}/ai-controls/platforms/{platform}", {
          params: { path: { wid, platform } },
          body: { enabled },
        }),
      ),
    changed(wid),
  );
}

/** `409 claim_required`, or `403` when someone else has the chat: show `error.message`. */
export function useSwitchChatAi(wid: string) {
  return useAction(
    ({ conversation_id, enabled }: { conversation_id: string; enabled: boolean }) =>
      data(
        api.PUT("/api/v1/workspaces/{wid}/conversations/{conversation_id}/ai", {
          params: { path: { wid, conversation_id } },
          body: { enabled },
        }),
      ),
    [chats(wid)],
  );
}

/**
 * "Reply with AI": put `result.data.text` in the write box (`useDraft`). Nothing is sent. It takes
 * some seconds: show `loading`.
 */
export function useDraftReply(wid: string) {
  return useAction((conversation_id: string) =>
    data(
      api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/ai-draft", {
        params: { path: { wid, conversation_id } },
      }),
    ),
  );
}

export function useResolveHandover(wid: string) {
  return useAction(
    (conversation_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/conversations/{conversation_id}/handover/resolve", {
          params: { path: { wid, conversation_id } },
        }),
      ),
    [chats(wid)],
  );
}

/** How many chats the AI couldn't answer. Only for the admin: `null` = don't load. */
export function useAiFailures(wid: string | null) {
  return useQuery(wid && failures(wid), async () => {
    const path = "/api/v1/workspaces/{wid}/ai-failures";
    return (await data(api.GET(path, { params: { path: { wid: wid! } } }))).count;
  });
}

/** The AI answers them one by one; the number goes down by itself. */
export function useRetryAiFailures(wid: string) {
  return useAction(
    () =>
      data(api.POST("/api/v1/workspaces/{wid}/ai-failures/retry", { params: { path: { wid } } })),
    [failures(wid)],
  );
}

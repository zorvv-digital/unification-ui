"use client";

import { api, data, type Schemas } from "./client";
import { useAction, useQuery } from "./query";

export type Channel = Schemas["Channel"];
export type MessengerPages = Schemas["MessengerPages"];

const channels = (wid: string) => `/api/v1/workspaces/${wid}/channels`;
/** A connected or disconnected channel also changes the write box of its chats. */
const changed = (wid: string) => [channels(wid), `/api/v1/workspaces/${wid}/conversations`];

/** Every account that was ever connected. `status: "needs_reauth"` = "Connection lost". */
export function useChannels(wid: string) {
  return useQuery(channels(wid), async () => {
    const path = "/api/v1/workspaces/{wid}/channels";
    return (await data(api.GET(path, { params: { path: { wid } } }))).items;
  });
}

/** Ids for Meta's windows (`FB.init`, `FB.login`). Needs `channels.manage`. */
export function useConnectConfig(wid: string | null) {
  return useQuery(wid && `${channels(wid)}/meta/config`, () =>
    data(
      api.GET("/api/v1/workspaces/{wid}/channels/meta/config", {
        params: { path: { wid: wid! } },
      }),
    ),
  );
}

/** With what Meta's signup window gave. The code works for 5 minutes: send it at once. */
export function useConnectWhatsApp(wid: string) {
  return useAction(
    (body: Schemas["WhatsAppConnect"]) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/channels/whatsapp/connect", {
          params: { path: { wid } },
          body,
        }),
      ),
    changed(wid),
  );
}

/** Then `window.location.assign(result.data.url)`. Instagram brings the person back. */
export function useStartInstagram(wid: string) {
  return useAction(() =>
    data(
      api.GET("/api/v1/workspaces/{wid}/channels/instagram/start", {
        params: { path: { wid } },
      }),
    ),
  );
}

/** The person's Pages, to pick one. `in_use` = connected to another business. */
export function useMessengerPages(wid: string) {
  return useAction((code: string) =>
    data(
      api.POST("/api/v1/workspaces/{wid}/channels/messenger/pages", {
        params: { path: { wid } },
        body: { code },
      }),
    ),
  );
}

export function useConnectMessenger(wid: string) {
  return useAction(
    (body: Schemas["MessengerConnect"]) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/channels/messenger/connect", {
          params: { path: { wid } },
          body,
        }),
      ),
    changed(wid),
  );
}

export function useDisconnectChannel(wid: string) {
  return useAction(
    (channel_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/channels/{channel_id}", {
          params: { path: { wid, channel_id } },
        }),
      ),
    changed(wid),
  );
}

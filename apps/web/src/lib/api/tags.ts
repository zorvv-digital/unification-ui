"use client";

import { api, data, type Schemas } from "./client";
import { useAction, useQuery } from "./query";

export type ManagedTag = Schemas["ManagedTag"];
/** On a contact or a chat. `ai`: the AI added it, show ✨. */
export type Tag = Schemas["Tag"];
export type TagColor = ManagedTag["color"];

const base = (wid: string) => `/api/v1/workspaces/${wid}`;
const tags = (wid: string) => `${base(wid)}/tags`;
/** Contacts and chats show their tags, and the tags page counts contacts. */
const changed = (wid: string) => [tags(wid), `${base(wid)}/contacts`, `${base(wid)}/conversations`];

/** All tags with `used`, `limit` and the switch `auto_tagging`. Everyone may look. */
export function useTags(wid: string) {
  return useQuery(tags(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/tags", { params: { path: { wid } } })),
  );
}

export function useAddTag(wid: string) {
  return useAction(
    (body: { name: string; description?: string; color: TagColor }) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/tags", {
          params: { path: { wid } },
          body: { description: "", ...body },
        }),
      ),
    [tags(wid)],
  );
}

/** Send only what changed. */
export function useChangeTag(wid: string) {
  return useAction(
    ({ tag_id, ...body }: Schemas["TagChange"] & { tag_id: string }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/tags/{tag_id}", {
          params: { path: { wid, tag_id } },
          body,
        }),
      ),
    changed(wid),
  );
}

/** Also removes it from every contact: ask first, with `contact_count`. */
export function useDeleteTag(wid: string) {
  return useAction(
    (tag_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/tags/{tag_id}", {
          params: { path: { wid, tag_id } },
        }),
      ),
    changed(wid),
  );
}

/** "AI adds tags automatically" */
export function useSwitchAutoTagging(wid: string) {
  return useAction(
    (auto_tagging: boolean) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/settings/tagging", {
          params: { path: { wid } },
          body: { auto_tagging },
        }),
      ),
    [tags(wid)],
  );
}

export function useTagContact(wid: string) {
  return useAction(
    ({ contact_id, tag_id }: { contact_id: string; tag_id: string }) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/contacts/{contact_id}/tags", {
          params: { path: { wid, contact_id } },
          body: { tag_id },
        }),
      ),
    changed(wid),
  );
}

/** The AI doesn't add it to this contact again. */
export function useUntagContact(wid: string) {
  return useAction(
    ({ contact_id, tag_id }: { contact_id: string; tag_id: string }) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/contacts/{contact_id}/tags/{tag_id}", {
          params: { path: { wid, contact_id, tag_id } },
        }),
      ),
    changed(wid),
  );
}

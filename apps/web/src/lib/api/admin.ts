"use client";

import { api, data, type Schemas } from "./client";
import { useAction, useList, useQuery } from "./query";

export type AdminWorkspace = Schemas["AdminWorkspace"];
export type Limits = Schemas["Limits"];

const LIST = "/api/v1/admin/workspaces";

export function useAdminWorkspaces(q?: string) {
  return useList(`${LIST}?${q ?? ""}`, (cursor) =>
    data(api.GET("/api/v1/admin/workspaces", { params: { query: { q, cursor } } })),
  );
}

export function useLimits(workspace_id: string | null) {
  return useQuery(workspace_id && `${LIST}/${workspace_id}/limits`, () =>
    data(
      api.GET("/api/v1/admin/workspaces/{workspace_id}/limits", {
        params: { path: { workspace_id: workspace_id! } },
      }),
    ),
  );
}

/** Send only the changed limits, for example `{ members: 40 }`. */
export function useChangeLimits(workspace_id: string) {
  return useAction(
    (body: Schemas["LimitsChange"]) =>
      data(
        api.PUT("/api/v1/admin/workspaces/{workspace_id}/limits", {
          params: { path: { workspace_id } },
          body,
        }),
      ),
    [LIST],
  );
}

export function useBlock() {
  return useAction(
    (workspace_id: string) =>
      data(
        api.POST("/api/v1/admin/workspaces/{workspace_id}/block", {
          params: { path: { workspace_id } },
        }),
      ),
    [LIST],
  );
}

export function useUnblock() {
  return useAction(
    (workspace_id: string) =>
      data(
        api.POST("/api/v1/admin/workspaces/{workspace_id}/unblock", {
          params: { path: { workspace_id } },
        }),
      ),
    [LIST],
  );
}

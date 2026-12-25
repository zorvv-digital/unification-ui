"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { api, data, type Schemas } from "./client";
import { useAction, useQuery } from "./query";

export type Me = Schemas["Me"];
export type Workspace = Me["workspaces"][number];
export type Permission = Workspace["permissions"][number];
export type Team = Schemas["Team"];
export type Member = Schemas["Member"];
export type Invite = Schemas["Invite"];

const ME = "/api/v1/me";
const members = (wid: string) => `/api/v1/workspaces/${wid}/members`;

/** Who is logged in, their businesses (last used first) and what they may do in each. */
export function useMe() {
  return useQuery(ME, () => data(api.GET("/api/v1/me")));
}

/** One of the person's businesses; `undefined` while loading or when they aren't in it. */
export function useWorkspace(wid: string): Workspace | undefined {
  return useMe().data?.workspaces.find((workspace) => workspace.id === wid);
}

/** Where a logged-in person starts: the last-used business, or making the first one. */
export function homePath(me: Me): string {
  const [last] = me.workspaces;
  return last ? `/w/${last.id}/inbox` : "/signup/business";
}

export type Gate =
  { state: "loading"; workspace?: undefined } | { state: "open" | "blocked"; workspace: Workspace };

/**
 * For the layout of `/w/{wid}`. Sends a logged-out person to `/login`, and a person who isn't in
 * this business (any more) to another one. `blocked`: show only the blocked message.
 */
export function useWorkspaceGate(wid: string): Gate {
  const router = useRouter();
  const { data: me, error } = useMe();
  const workspace = me?.workspaces.find(({ id }) => id === wid);
  const loggedOut = error?.status === 401;
  const elsewhere = loggedOut ? "/login" : me && !workspace ? homePath(me) : null;

  useEffect(() => {
    if (elsewhere) router.replace(elsewhere);
  }, [router, elsewhere]);

  if (elsewhere || !workspace) return { state: "loading" };
  return { state: workspace.status === "blocked" ? "blocked" : "open", workspace };
}

/** Hide what the person isn't allowed to do. The backend checks it again. */
export function can(workspace: Workspace | undefined, permission: Permission): boolean {
  return workspace?.permissions.includes(permission) ?? false;
}

export function useSwitchWorkspace() {
  return useAction(
    (workspace_id: string) =>
      data(api.PUT("/api/v1/me/current-workspace", { body: { workspace_id } })),
    [ME],
  );
}

export function useCreateWorkspace() {
  return useAction(
    (body: Schemas["NewWorkspace"]) => data(api.POST("/api/v1/workspaces", { body })),
    [ME],
  );
}

export function useChangeWorkspace(wid: string) {
  return useAction(
    (body: Schemas["WorkspaceSettingsChange"]) =>
      data(api.PATCH("/api/v1/workspaces/{wid}", { params: { path: { wid } }, body })),
    [ME],
  );
}

/** Members (removed ones too), waiting invites and seats. Admin only. */
export function useTeam(wid: string) {
  return useQuery(members(wid), () =>
    data(api.GET("/api/v1/workspaces/{wid}/members", { params: { path: { wid } } })),
  );
}

/** Ids and names of the active members, for everyone. */
export function useMemberNames(wid: string) {
  return useQuery(`${members(wid)}/names`, async () => {
    const path = "/api/v1/workspaces/{wid}/members/names";
    return (await data(api.GET(path, { params: { path: { wid } } }))).items;
  });
}

/** `permissions` = all that are on, not only the changed one. */
export function useChangePermissions(wid: string) {
  return useAction(
    ({ member_id, permissions }: { member_id: string; permissions: Permission[] }) =>
      data(
        api.PATCH("/api/v1/workspaces/{wid}/members/{member_id}", {
          params: { path: { wid, member_id } },
          body: { permissions },
        }),
      ),
    [members(wid)],
  );
}

export function useRemoveMember(wid: string) {
  return useAction(
    (member_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/members/{member_id}", {
          params: { path: { wid, member_id } },
        }),
      ),
    [members(wid)],
  );
}

export function useRestoreMember(wid: string) {
  return useAction(
    (member_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/members/{member_id}/restore", {
          params: { path: { wid, member_id } },
        }),
      ),
    [members(wid)],
  );
}

/** `409 member_removed`: the person was removed; `error.details.member_id` is for "Restore". */
export function useInvite(wid: string) {
  return useAction(
    (body: Schemas["NewInvite"]) =>
      data(api.POST("/api/v1/workspaces/{wid}/invites", { params: { path: { wid } }, body })),
    [members(wid)],
  );
}

export function useResendInvite(wid: string) {
  return useAction(
    (invite_id: string) =>
      data(
        api.POST("/api/v1/workspaces/{wid}/invites/{invite_id}/resend", {
          params: { path: { wid, invite_id } },
        }),
      ),
    [members(wid)],
  );
}

export function useCancelInvite(wid: string) {
  return useAction(
    (invite_id: string) =>
      data(
        api.DELETE("/api/v1/workspaces/{wid}/invites/{invite_id}", {
          params: { path: { wid, invite_id } },
        }),
      ),
    [members(wid)],
  );
}

/** Business name and invited email of an invite link. Works without login. */
export function useInvitePreview(token: string) {
  return useQuery(`/api/v1/invites/${token}`, () =>
    data(api.GET("/api/v1/invites/{token}", { params: { path: { token } } })),
  );
}

/** After the Google login. The answer holds the business to open. */
export function useAcceptInvite(token: string) {
  return useAction(
    () => data(api.POST("/api/v1/invites/{token}/accept", { params: { path: { token } } })),
    [ME],
  );
}

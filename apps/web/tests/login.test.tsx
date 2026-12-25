import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, test, vi } from "vitest";

import { homePath, type Me, useWorkspaceGate } from "@/lib/api/identity";
import { useTeam } from "@/lib/api/identity";
import { useLogIn, useLogOut } from "@/lib/auth/hooks";
import { localLogin } from "@/lib/auth/local";
import { supabaseLogin } from "@/lib/auth/supabase";

const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));

type Answer = { status?: number; body: object };
let answers: Record<string, Answer> = {};
let calls: Request[] = [];

beforeEach(() => {
  localStorage.clear();
  window.history.replaceState(null, "", "/");
  replace.mockClear();
  answers = {};
  calls = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const request = new Request(input, init);
    calls.push(request);
    const { status = 200, body } = answers[new URL(request.url).pathname] ?? { body: {} };
    return Response.json(body, { status });
  });
});

const workspace = (id: string, status = "active") => ({ id, name: id, status, permissions: [] });
const me = (...workspaces: object[]) =>
  ({ user: { id: "u1", name: "Omar" }, workspaces }) as unknown as Me;

describe("landing rules", () => {
  test("Last-used business opens", () => {
    expect(homePath(me(workspace("b"), workspace("a")))).toBe("/w/b/inbox");
  });

  test("No business: /signup/business opens", () => {
    expect(homePath(me())).toBe("/signup/business");
  });
});

describe("inside a business", () => {
  test("a member sees it", async () => {
    answers["/api/v1/me"] = { body: me(workspace("a")) };
    const { result } = renderHook(() => useWorkspaceGate("a"));
    expect(result.current.state).toBe("loading");
    await waitFor(() => expect(result.current.state).toBe("open"));
    expect(replace).not.toHaveBeenCalled();
  });

  test("a blocked business shows only the message", async () => {
    answers["/api/v1/me"] = { body: me(workspace("a", "blocked")) };
    const { result } = renderHook(() => useWorkspaceGate("a"));
    await waitFor(() => expect(result.current.state).toBe("blocked"));
  });

  test("logged out: goes to /login", async () => {
    answers["/api/v1/me"] = { status: 401, body: { error: "not_authenticated", message: "x" } };
    renderHook(() => useWorkspaceGate("a"));
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/login"));
  });

  test("a removed person goes to another business at their next call", async () => {
    answers["/api/v1/me"] = { body: me(workspace("a"), workspace("b")) };
    const { result } = renderHook(() => ({ gate: useWorkspaceGate("a"), team: useTeam("a") }));
    await waitFor(() => expect(result.current.gate.state).toBe("open"));

    answers["/api/v1/me"] = { body: me(workspace("b")) };
    answers["/api/v1/workspaces/a/members"] = {
      status: 404,
      body: { error: "not_found", message: "Not found." },
    };
    await act(result.current.team.reload);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/w/b/inbox"));
  });
});

describe("test login", () => {
  test("logs in, sends the token with every call, logs out on this device", async () => {
    answers["/api/v1/local-login/log-in"] = { body: { access_token: "t1" } };
    answers["/api/v1/workspaces/a/members"] = { body: {} };
    const { result } = renderHook(() => ({ logIn: useLogIn(), logOut: useLogOut() }));
    const input = { email: "omar@example.com", password: "12345678" };
    await act(async () => void (await result.current.logIn.run(input)));

    const team = renderHook(() => useTeam("a"));
    await waitFor(() => expect(team.result.current.loading).toBe(false));
    expect(calls.at(-1)?.headers.get("Authorization")).toBe("Bearer t1");

    await act(async () => void (await result.current.logOut.run()));
    expect(await localLogin.getAccessToken()).toBeNull();
  });

  test("Wrong password: the message, and no session", async () => {
    const message = "Email or password is incorrect.";
    answers["/api/v1/local-login/log-in"] = {
      status: 401,
      body: { error: "wrong_login", message },
    };
    const { result } = renderHook(() => useLogIn());
    await act(async () => void (await result.current.run({ email: "a@b.c", password: "x" })));
    expect(result.current.error?.message).toBe(message);
    expect(await localLogin.getAccessToken()).toBeNull();
  });

  test("a link from an email logs in and cleans the address", async () => {
    window.history.replaceState(null, "", "/#local_login=t2");
    expect(await localLogin.getAccessToken()).toBe("t2");
    expect(window.location.hash).toBe("");
  });
});

describe("Supabase login", () => {
  const authError = (code: string, status = 400) => ({ code, status, message: code });

  function service(auth: object) {
    return supabaseLogin("https://x.supabase.co", "key", { auth } as never);
  }

  test("signup sends the name; a taken email is an error", async () => {
    const signUp = vi.fn().mockResolvedValue({ data: { user: { identities: [{}] } }, error: null });
    const input = { name: "Sara", email: "sara@x.ae", password: "12345678" };
    await service({ signUp }).signUp(input);
    expect(signUp.mock.calls[0][0].options.data).toEqual({ full_name: "Sara" });

    signUp.mockResolvedValue({ data: { user: { identities: [] } }, error: null });
    await expect(service({ signUp }).signUp(input)).rejects.toThrow(
      "This email already has an account. Log in.",
    );
  });

  test("Wrong password", async () => {
    const signInWithPassword = async () => ({ error: authError("invalid_credentials") });
    await expect(
      service({ signInWithPassword }).logIn({ email: "a@b.c", password: "x" }),
    ).rejects.toThrow("Email or password is incorrect.");
  });

  test("Google comes back to the invite", async () => {
    const signInWithOAuth = vi.fn().mockResolvedValue({ error: null });
    await service({ signInWithOAuth }).continueWithGoogle("/invite/abc");
    expect(signInWithOAuth.mock.calls[0][0]).toEqual({
      provider: "google",
      options: { redirectTo: "http://localhost:3000/invite/abc" },
    });
  });

  test("Expired link", async () => {
    const getSession = async () => ({ data: { session: null } });
    await expect(service({ getSession }).setNewPassword("12345678")).rejects.toMatchObject({
      code: "link_invalid",
      message: "This link is no longer valid. Send a new link.",
    });
  });

  test("Logout on one device", async () => {
    const signOut = vi.fn().mockResolvedValue({ error: null });
    await service({ signOut }).logOut();
    expect(signOut).toHaveBeenCalledWith({ scope: "local" });
  });
});

import { File as NodeFile } from "node:buffer";
import { readdirSync, readFileSync } from "node:fs";

import { act, renderHook, waitFor } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";

import { useChangeAiControls, useDraftReply } from "@/lib/api/ai";
import { can, useInvite, useMe, useWorkspace } from "@/lib/api/identity";
import { useConversations, useDraft } from "@/lib/api/inbox";
import { useProductImport, useUploadFile } from "@/lib/api/knowledge";
import { useAgentVersions, usePlaygroundChat, useReportReply } from "@/lib/api/playground";

const requests: Request[] = [];

function backend(answer: (request: Request) => object) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const request = input as Request;
    requests.push(request.clone());
    return Response.json(answer(request));
  });
}

beforeEach(() => {
  requests.length = 0;
  localStorage.clear();
});

test("every call of the backend has a hook", () => {
  const folder = "src/lib/api";
  const schema = readFileSync(`${folder}/schema.d.ts`, "utf8");
  const code = readdirSync(folder)
    .filter((name) => name !== "schema.d.ts")
    .map((name) => readFileSync(`${folder}/${name}`, "utf8"))
    .join("\n");
  const paths = schema.slice(0, schema.indexOf("export type webhooks"));
  const missing: string[] = [];
  for (const [, path, methods] of paths.matchAll(/^ {4}"([^"]+)": \{\n([\s\S]*?)\n {4}\};/gm)) {
    // These two have their own code: health.ts and realtime/events.ts.
    if (path === "/health" || path.endsWith("/events")) continue;
    for (const [, method] of methods.matchAll(/^ {8}(get|put|post|delete|patch): /gm)) {
      const call = `api.${method.toUpperCase()}(`;
      const direct = code.includes(`${call}"${path}"`);
      const named = code.includes(`const path = "${path}"`) && code.includes(`${call}path`);
      if (!direct && !named) missing.push(`${method} ${path}`);
    }
  }
  expect(paths.length).toBeGreaterThan(1000);
  expect(missing).toEqual([]);
});

test("permissions come from the open business", async () => {
  backend(() => ({
    user: { id: "u1" },
    workspaces: [
      { id: "a", permissions: ["contacts.export"] },
      { id: "b", permissions: [] },
    ],
  }));
  const { result } = renderHook(() => ({
    me: useMe(),
    a: useWorkspace("a"),
    b: useWorkspace("b"),
  }));
  await waitFor(() => expect(result.current.me.loading).toBe(false));
  expect(can(result.current.a, "contacts.export")).toBe(true);
  expect(can(result.current.b, "contacts.export")).toBe(false);
  expect(can(undefined, "contacts.export")).toBe(false);
});

test("filters are sent; the ones left out are not", async () => {
  backend(() => ({ items: [], next_cursor: null }));
  const { result } = renderHook(() =>
    useConversations("w1", { channel: "instagram", unread: true, from: "2026-12-24" }),
  );
  await waitFor(() => expect(result.current.loading).toBe(false));
  expect(new URL(requests[0].url).search).toBe("?channel=instagram&unread=true&from=2026-12-24");
});

test("only the changed AI setting is sent, and open chats load again", async () => {
  backend((request) =>
    request.method === "GET" ? { items: [], next_cursor: null } : { enabled: true },
  );
  const { result } = renderHook(() => ({
    chats: useConversations("w1", { ai: "off" }),
    change: useChangeAiControls("w1"),
  }));
  await waitFor(() => expect(result.current.chats.loading).toBe(false));
  await act(async () => void (await result.current.change.run({ enabled: true })));
  expect(requests.map((request) => request.method)).toEqual(["GET", "PATCH", "GET"]);
  expect(await requests[1].json()).toEqual({ enabled: true });
});

test("a draft gives a text and sends nothing", async () => {
  backend(() => ({ text: "Yes, it is blue." }));
  const { result } = renderHook(() => useDraftReply("w1"));
  await act(async () => {
    const draft = await result.current.run("c1");
    expect(draft).toEqual({ ok: true, data: { text: "Yes, it is blue." } });
  });
  expect(requests.map((request) => new URL(request.url).pathname)).toEqual([
    "/api/v1/workspaces/w1/conversations/c1/ai-draft",
  ]);
});

test("a report shows the new version and the summary in the chat", async () => {
  backend((request) =>
    request.method === "GET" ? { items: [], next_cursor: null } : { summary: "Shorter now." },
  );
  const { result } = renderHook(() => ({
    chat: usePlaygroundChat("w1"),
    versions: useAgentVersions("w1"),
    report: useReportReply("w1"),
  }));
  await waitFor(() => expect(result.current.versions.loading).toBe(false));
  requests.length = 0;
  await act(async () => {
    const done = await result.current.report.run({ reply_id: "r1", feedback: "Too long" });
    expect(done).toEqual({ ok: true, data: { summary: "Shorter now." } });
  });
  expect(requests.map(({ method, url }) => `${method} ${url.split("/playground/")[1]}`)).toEqual([
    "POST messages/r1/report",
    "GET messages",
    "GET versions",
  ]);
  expect(await requests[0].json()).toEqual({ feedback: "Too long" });
});

test("an invite sends the email", async () => {
  backend(() => ({ id: "i1" }));
  const { result } = renderHook(() => useInvite("w1"));
  await act(async () => void (await result.current.run({ email: "sara@x.ae" })));
  expect(requests[0].method).toBe("POST");
  expect(await requests[0].json()).toEqual({ email: "sara@x.ae" });
});

test("a file is sent as a form", async () => {
  // jsdom has its own File and FormData, which Node's fetch doesn't take. Use Node's.
  const form = await new Response(new URLSearchParams("a=b")).formData();
  vi.stubGlobal("FormData", form.constructor);
  vi.stubGlobal("File", NodeFile);
  backend(() => ({ id: "f1" }));
  const { result } = renderHook(() => useUploadFile("w1"));
  await act(async () => void (await result.current.run(new File(["x"], "Price list.pdf"))));
  expect(requests[0].headers.get("content-type")).toMatch(/^multipart\/form-data; boundary=/);
  expect(await requests[0].text()).toContain('filename="Price list.pdf"');
  vi.unstubAllGlobals();
});

test("a running import is asked again every 2 seconds until it is done", async () => {
  vi.useFakeTimers();
  let status = "running";
  backend(() => ({ status }));
  const { result } = renderHook(() => useProductImport("w1", "i1"));
  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(result.current.data?.status).toBe("running");

  status = "done";
  await act(() => vi.advanceTimersByTimeAsync(2000));
  expect(result.current.data?.status).toBe("done");
  await act(() => vi.advanceTimersByTimeAsync(10_000));
  expect(requests).toHaveLength(2);
  vi.useRealTimers();
});

test("Switch and return: unsent text stays in its chat", () => {
  const { result, rerender } = renderHook(({ chat }) => useDraft("u1", chat), {
    initialProps: { chat: "a" },
  });
  act(() => result.current[1]("I'll check"));
  rerender({ chat: "b" });
  expect(result.current[0]).toBe("");
  rerender({ chat: "a" });
  expect(result.current[0]).toBe("I'll check");
});

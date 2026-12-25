import { act, renderHook, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";

import { ApiError } from "@/lib/api/error";
import { refresh, useAction, useList, useQuery } from "@/lib/api/query";

test("two components with the same data ask the backend once", async () => {
  const load = vi.fn(async () => "Sara");
  const { result } = renderHook(() => [useQuery("/a", load), useQuery("/a", load)]);
  expect(result.current[0].loading).toBe(true);
  await waitFor(() => expect(result.current.map((query) => query.data)).toEqual(["Sara", "Sara"]));
  expect(load).toHaveBeenCalledTimes(1);
});

test("a null key loads nothing", () => {
  const load = vi.fn();
  renderHook(() => useQuery(null, load));
  expect(load).not.toHaveBeenCalled();
});

test("an error keeps the last answer, and loading again clears it", async () => {
  const load = vi.fn(async () => "Sara");
  const { result } = renderHook(() => useQuery("/a", load));
  await waitFor(() => expect(result.current.data).toBe("Sara"));

  load.mockRejectedValueOnce(new ApiError(403, "forbidden", "You can't open this."));
  await act(result.current.reload);
  expect(result.current).toMatchObject({ data: "Sara", loading: false });
  expect(result.current.error?.message).toBe("You can't open this.");

  await act(result.current.reload);
  expect(result.current.error).toBeUndefined();
});

test("an older, slower answer never replaces a newer one", async () => {
  const answers: ((value: string) => void)[] = [];
  const load = () => new Promise<string>((resolve) => answers.push(resolve));
  const { result } = renderHook(() => useQuery("/a", load));
  act(() => void result.current.reload());
  await act(async () => answers[1]("new"));
  await act(async () => answers[0]("old"));
  expect(result.current.data).toBe("new");
});

test("a list loads more pages, and loads the same number again", async () => {
  const pages: Record<string, { items: string[]; next_cursor: string | null }> = {
    first: { items: ["a", "b"], next_cursor: "p2" },
    p2: { items: ["c"], next_cursor: null },
  };
  const { result } = renderHook(() => useList("/list", async (cursor) => pages[cursor ?? "first"]));
  await waitFor(() => expect(result.current.items).toEqual(["a", "b"]));
  expect(result.current.hasMore).toBe(true);

  await act(result.current.loadMore);
  expect(result.current.items).toEqual(["a", "b", "c"]);
  expect(result.current.hasMore).toBe(false);

  pages.first.items = ["new", "a"];
  await act(() => refresh("/list"));
  expect(result.current.items).toEqual(["new", "a", "c"]);
});

test("an action loads the data it changed again", async () => {
  const names = ["Omar"];
  const { result } = renderHook(() => ({
    list: useQuery("/members", async () => [...names]),
    add: useAction(async (name: string) => void names.push(name), ["/members"]),
  }));
  await waitFor(() => expect(result.current.list.data).toEqual(["Omar"]));

  await act(async () => void (await result.current.add.run("Mariam")));
  expect(result.current.list.data).toEqual(["Omar", "Mariam"]);
});

test("an action that fails returns the error and doesn't throw", async () => {
  const full = new ApiError(403, "limit_reached", "You've reached 20 team members.");
  const { result } = renderHook(() => useAction(() => Promise.reject(full)));
  const answer = await act(() => result.current.run());
  expect(answer).toEqual({ ok: false, error: full });
  expect(result.current).toMatchObject({ loading: false, error: full });
});

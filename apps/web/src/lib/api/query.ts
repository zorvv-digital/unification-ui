"use client";

import { useCallback, useState, useSyncExternalStore } from "react";

import { ApiError } from "./error";

export type Query<T> = {
  /** The last answer. Stays in place while it is loaded again. */
  data: T | undefined;
  /** True until the first answer or error. */
  loading: boolean;
  error: ApiError | undefined;
  reload: () => Promise<void>;
};

export type List<T> = Omit<Query<T[]>, "data"> & {
  items: T[];
  hasMore: boolean;
  loadingMore: boolean;
  /** The next page. Safe to call again and again while scrolling. */
  loadMore: () => Promise<void>;
};

export type Result<T> = { ok: true; data: T } | { ok: false; error: ApiError };

export type Action<Input, Output> = {
  /** Does it. Never throws: check `ok`. */
  run: (input: Input) => Promise<Result<Output>>;
  /** True while it is working. */
  loading: boolean;
  /** Why the last try failed; gone at the next try. */
  error: ApiError | undefined;
};

type State = { data: unknown; loading: boolean; error: ApiError | undefined };
type Entry = {
  state: State;
  load: (last: unknown) => Promise<unknown>;
  listeners: Set<() => void>;
  /** Number of the newest request; older answers are ignored. */
  request: number;
};

const IDLE: State = { data: undefined, loading: true, error: undefined };
const entries = new Map<string, Entry>();

function set(entry: Entry, state: State) {
  entry.state = state;
  entry.listeners.forEach((listener) => listener());
}

async function run(entry: Entry, load = entry.load): Promise<void> {
  const request = ++entry.request;
  try {
    const data = await load(entry.state.data);
    if (request === entry.request) set(entry, { data, loading: false, error: undefined });
  } catch (cause) {
    if (request === entry.request)
      set(entry, { ...entry.state, loading: false, error: ApiError.wrap(cause) });
  }
}

/**
 * Loads `key` once for all components that use it, and shares the answer between them.
 * `key: null` = don't load yet.
 */
export function useQuery<T>(
  key: string | null,
  load: (last: T | undefined) => Promise<T>,
): Query<T> {
  const subscribe = useCallback(
    (listener: () => void) => {
      if (key === null) return () => {};
      const known = entries.get(key);
      const entry: Entry = known ?? {
        state: IDLE,
        load: load as Entry["load"],
        listeners: new Set(),
        request: 0,
      };
      entry.listeners.add(listener);
      if (!known) {
        entries.set(key, entry);
        void run(entry);
      }
      return () => {
        entry.listeners.delete(listener);
        // Nobody shows it any more: forget it, so the next screen gets fresh data.
        if (entry.listeners.size === 0) entries.delete(key);
      };
    },
    // `load` is described completely by `key`.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [key],
  );
  const snapshot = () => (key === null ? IDLE : (entries.get(key)?.state ?? IDLE));
  const state = useSyncExternalStore(subscribe, snapshot, () => IDLE);

  const reload = useCallback(async () => {
    const entry = key === null ? undefined : entries.get(key);
    if (entry) await run(entry);
  }, [key]);

  return { ...state, data: state.data as T | undefined, reload };
}

type Pages<T> = { items: T[]; next: string | null; pages: number };

/** A list that grows while scrolling. Loading it again keeps as many pages as were on screen. */
export function useList<T>(
  key: string | null,
  loadPage: (cursor?: string) => Promise<{ items: T[]; next_cursor: string | null }>,
): List<T> {
  const { data, loading, error, reload } = useQuery<Pages<T>>(key, async (last) => {
    const all: Pages<T> = { items: [], next: null, pages: 0 };
    do {
      const page = await loadPage(all.next ?? undefined);
      all.items.push(...page.items);
      all.next = page.next_cursor;
      all.pages++;
    } while (all.next && all.pages < (last?.pages ?? 1));
    return all;
  });
  const [loadingMore, setLoadingMore] = useState(false);

  async function loadMore() {
    const entry = key === null ? undefined : entries.get(key);
    if (!entry || !data?.next || loadingMore) return;
    const next = data.next;
    setLoadingMore(true);
    await run(entry, async () => {
      const page = await loadPage(next);
      return {
        items: [...data.items, ...page.items],
        next: page.next_cursor,
        pages: data.pages + 1,
      };
    });
    setLoadingMore(false);
  }

  return {
    items: data?.items ?? [],
    hasMore: Boolean(data?.next),
    loading,
    loadingMore,
    error,
    reload,
    loadMore,
  };
}

/** Load everything on screen again whose key starts with `prefix` (default: everything). */
export async function refresh(prefix = ""): Promise<void> {
  await Promise.all(
    [...entries].filter(([key]) => key.startsWith(prefix)).map(([, entry]) => run(entry)),
  );
}

/** One thing a person does. When it worked, the data under `changes` is loaded again. */
export function useAction<Input = void, Output = void>(
  call: (input: Input) => Promise<Output>,
  changes: string[] = [],
): Action<Input, Output> {
  const [state, setState] = useState<{ loading: boolean; error?: ApiError }>({ loading: false });

  async function runAction(input: Input): Promise<Result<Output>> {
    setState({ loading: true });
    try {
      const data = await call(input);
      await Promise.all(changes.map(refresh));
      setState({ loading: false });
      return { ok: true, data };
    } catch (cause) {
      const error = ApiError.wrap(cause);
      setState({ loading: false, error });
      return { ok: false, error };
    }
  }

  return { run: runAction, loading: state.loading, error: state.error };
}

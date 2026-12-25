"use client";

import { useCallback, useEffect, useSyncExternalStore } from "react";

import { ApiError } from "./error";

export type Query<T> = {
  /** The last answer. Stays in place while it is loaded again. */
  data: T | undefined;
  /** True until the first answer or error. */
  loading: boolean;
  error: ApiError | undefined;
  reload: () => Promise<void>;
};

type State = { data: unknown; loading: boolean; error: ApiError | undefined };
type Entry = {
  state: State;
  load: () => Promise<unknown>;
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

async function run(entry: Entry): Promise<void> {
  const request = ++entry.request;
  try {
    const data = await entry.load();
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
export function useQuery<T>(key: string | null, load: () => Promise<T>): Query<T> {
  const subscribe = useCallback(
    (listener: () => void) => {
      if (key === null) return () => {};
      let entry = entries.get(key);
      const isNew = !entry;
      if (!entry) {
        entry = { state: IDLE, load, listeners: new Set(), request: 0 };
        entries.set(key, entry);
      }
      entry.listeners.add(listener);
      if (isNew) void run(entry);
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

  useEffect(() => {
    const entry = key === null ? undefined : entries.get(key);
    if (entry) entry.load = load;
  });

  const reload = useCallback(async () => {
    const entry = key === null ? undefined : entries.get(key);
    if (entry) await run(entry);
  }, [key]);

  return {
    ...(state as { data: T | undefined; loading: boolean; error?: ApiError }),
    reload,
  } as Query<T>;
}

/** Load everything on screen again whose key starts with `prefix` (default: everything). */
export async function refresh(prefix = ""): Promise<void> {
  await Promise.all(
    [...entries].filter(([key]) => key.startsWith(prefix)).map(([, entry]) => run(entry)),
  );
}

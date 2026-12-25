import { login } from "@/lib/auth/service";
import { API_URL } from "@/lib/env";

export type LiveEvent = { type: string; data: Record<string, string> };
export type LiveStatus = "live" | "reconnecting";

type Options = {
  workspaceId: string;
  onEvent: (event: LiveEvent) => void;
  onStatus: (status: LiveStatus) => void;
  /** The stream is back after a break: load what is on screen again, so nothing is missed. */
  onReconnect: () => void;
  /** Logged out, or not in this business any more. */
  onRefused: () => void;
};

const RETRY_MS = [1000, 2000, 5000, 10000];
/** The backend writes at least every 15 s. Silence for longer means a dead connection. */
const SILENCE_MS = 40_000;

function parse(block: string): LiveEvent | null {
  const event: LiveEvent = { type: "", data: {} };
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) event.type = line.slice(7);
    if (line.startsWith("data: ")) event.data = JSON.parse(line.slice(6));
  }
  return event.type ? event : null;
}

/**
 * Keeps one stream per business open. Uses `fetch` and not `EventSource`: that one can't send
 * the login header, and a token in the address ends up in logs. Returns a function that closes it.
 */
export function openEvents({
  workspaceId,
  onEvent,
  onStatus,
  onReconnect,
  onRefused,
}: Options): () => void {
  const closed = new AbortController();
  let wasOpen = false;
  let failures = 0;

  async function readOnce() {
    const connection = new AbortController();
    const stop = () => connection.abort();
    closed.signal.addEventListener("abort", stop);
    let silence = setTimeout(stop, SILENCE_MS);
    try {
      const token = await login.getAccessToken();
      const response = await fetch(`${API_URL}/api/v1/workspaces/${workspaceId}/events`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        signal: connection.signal,
        cache: "no-store",
      });
      if (response.status >= 400 && response.status < 500) onRefused();
      if (!response.ok || !response.body) throw new Error(`Stream refused: ${response.status}`);

      failures = 0;
      onStatus("live");
      if (wasOpen) onReconnect();
      wasOpen = true;

      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) return;
        clearTimeout(silence);
        silence = setTimeout(stop, SILENCE_MS);
        const blocks = (buffer + value).split("\n\n");
        buffer = blocks.pop() ?? "";
        for (const block of blocks) {
          const event = parse(block);
          if (event) onEvent(event);
        }
      }
    } finally {
      clearTimeout(silence);
      closed.signal.removeEventListener("abort", stop);
    }
  }

  async function run() {
    while (!closed.signal.aborted) {
      await readOnce().catch(() => {});
      if (closed.signal.aborted) return;
      onStatus("reconnecting");
      const wait = RETRY_MS[Math.min(failures++, RETRY_MS.length - 1)];
      await new Promise((resolve) => setTimeout(resolve, wait));
    }
  }

  void run();
  return () => closed.abort();
}

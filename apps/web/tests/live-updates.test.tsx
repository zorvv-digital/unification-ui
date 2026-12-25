import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { ConnectionBadge } from "@/components/connection-badge";
import { useQuery } from "@/lib/api/query";

/** A backend whose streams the test opens, writes to and drops. */
function fakeStreams() {
  const streams: ReadableStreamDefaultController<Uint8Array>[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (_, init) => {
    const body = new ReadableStream<Uint8Array>({
      start(stream) {
        streams.push(stream);
        init?.signal?.addEventListener("abort", () => stream.error(new Error("aborted")));
      },
    });
    return new Response(body, { headers: { "Content-Type": "text/event-stream" } });
  });
  return streams;
}

const messages = { onServer: ["Hi"] };

function Chat() {
  const path = "/api/v1/workspaces/w1/conversations/c1/messages";
  const { data } = useQuery(path, async () => [...messages.onServer]);
  return <p>{data?.join(", ")}</p>;
}

beforeEach(() => {
  vi.useFakeTimers();
  messages.onServer = ["Hi"];
});
afterEach(() => vi.useRealTimers());

const settle = (ms = 0) => act(() => vi.advanceTimersByTimeAsync(ms));

test("connection drops: reconnects, then shows the message that arrived meanwhile", async () => {
  const streams = fakeStreams();
  render(
    <>
      <ConnectionBadge workspaceId="w1" />
      <Chat />
    </>,
  );
  await settle();
  expect(screen.getByRole("status")).toHaveTextContent("Live");
  expect(screen.getByText("Hi")).toBeInTheDocument();

  streams[0].close();
  await settle();
  expect(screen.getByRole("status")).toHaveTextContent("Reconnecting…");
  messages.onServer.push("Is the blue one available?");

  await settle(1000);
  expect(streams).toHaveLength(2);
  expect(screen.getByRole("status")).toHaveTextContent("Live");
  expect(screen.getByText("Hi, Is the blue one available?")).toBeInTheDocument();
});

test("an event loads the changed data again", async () => {
  const streams = fakeStreams();
  render(
    <>
      <ConnectionBadge workspaceId="w1" />
      <Chat />
    </>,
  );
  await settle();
  messages.onServer.push("Hello?");

  // Split in the middle, as a network may do.
  const bytes = new TextEncoder().encode('event: message.created\ndata: {"id":"m1"}\n\n');
  streams[0].enqueue(bytes.slice(0, 20));
  streams[0].enqueue(bytes.slice(20));
  await settle();

  expect(screen.getByText("Hi, Hello?")).toBeInTheDocument();
});

test("a silent connection is replaced", async () => {
  const streams = fakeStreams();
  render(<ConnectionBadge workspaceId="w1" />);
  await settle();

  await settle(42_000);

  expect(streams.length).toBeGreaterThan(1);
});

test("a refused stream asks again who is logged in", async () => {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 404 }));
  const loadMe = vi.fn(async () => "me");
  function Me() {
    return <p>{useQuery("/api/v1/me", loadMe).data}</p>;
  }
  render(
    <>
      <Me />
      <ConnectionBadge workspaceId="w1" />
    </>,
  );
  await settle();
  expect(loadMe).toHaveBeenCalledTimes(2);
});

import { render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";

import Home from "@/app/page";

function answer(status: number, body: object) {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json(body, { status }));
}

test("shows ok when the API and database work", async () => {
  answer(200, { status: "ok", database: "ok" });
  render(<Home />);
  expect(await screen.findByText("API: ok · Database: ok")).toBeInTheDocument();
});

test("shows degraded when the database is down", async () => {
  answer(503, { status: "degraded", database: "unreachable" });
  render(<Home />);
  expect(await screen.findByText("API: degraded · Database: unreachable")).toBeInTheDocument();
});

test("says so when the API can't be reached", async () => {
  vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
  render(<Home />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Can't reach the server.");
});

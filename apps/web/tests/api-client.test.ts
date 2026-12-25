import { expect, test, vi } from "vitest";

import { api } from "@/lib/api/client";
import { ApiError } from "@/lib/api/error";

test("GET /health is typed and calls the API address", async () => {
  const fetch = vi
    .spyOn(globalThis, "fetch")
    .mockResolvedValue(Response.json({ status: "ok", database: "ok" }));

  const { data } = await api.GET("/health");

  expect(data?.status).toBe("ok");
  expect((fetch.mock.calls[0][0] as Request).url).toBe("http://localhost:8000/health");
});

test("a failed call throws the backend's message, code and fields", async () => {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(
    Response.json(
      { error: "limit_reached", message: "You've reached 20 team members.", limit: 20 },
      { status: 403 },
    ),
  );

  const error = await api.GET("/health").catch((cause: unknown) => cause);

  expect(error).toBeInstanceOf(ApiError);
  expect(error).toMatchObject({
    status: 403,
    code: "limit_reached",
    message: "You've reached 20 team members.",
    details: { limit: 20 },
  });
});

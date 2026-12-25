import createClient, { type Middleware } from "openapi-fetch";

import { getAccessToken } from "@/lib/auth/token";
import { API_URL } from "@/lib/env";

import { ApiError } from "./error";
import type { paths } from "./schema";

const bearer: Middleware = {
  async onRequest({ request }) {
    const token = await getAccessToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    return request;
  },
  async onResponse({ response }) {
    if (!response.ok) throw await ApiError.from(response);
    return response;
  },
};

/** Typed calls to the backend. A call that fails throws an `ApiError`. */
export const api = createClient<paths>({
  baseUrl: API_URL,
  // Looked up on every call, so tests can replace it.
  fetch: (request) => globalThis.fetch(request),
});
api.use(bearer);

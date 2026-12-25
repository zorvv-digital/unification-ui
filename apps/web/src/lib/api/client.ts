import createClient, { type Middleware } from "openapi-fetch";

import { login } from "@/lib/auth/service";
import { API_URL } from "@/lib/env";

import { ApiError } from "./error";
import { refresh } from "./query";
import type { components, paths } from "./schema";

export type Schemas = components["schemas"];

const ME = "/api/v1/me";

/** Logged out, removed from the business, or blocked: `useWorkspaceGate` then acts on the new `/me`. */
function changesMyAccess({ status, code }: ApiError) {
  return status === 401 || status === 404 || code === "workspace_blocked";
}

const bearer: Middleware = {
  async onRequest({ request }) {
    const token = await login.getAccessToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    return request;
  },
  async onResponse({ request, response }) {
    if (response.ok) return response;
    const error = await ApiError.from(response);
    if (!request.url.endsWith(ME) && changesMyAccess(error)) void refresh(ME);
    throw error;
  },
};

/** Typed calls to the backend. A call that fails throws an `ApiError`. */
export const api = createClient<paths>({
  baseUrl: API_URL,
  // Looked up on every call, so tests can replace it.
  fetch: (request) => globalThis.fetch(request),
});
api.use(bearer);

/** The answer itself: `await data(api.GET("/api/v1/me"))`. */
export async function data<T>(call: Promise<{ data?: T }>): Promise<T> {
  return (await call).data as T;
}

/** Options that send one file as a form. */
export function fileForm(file: File) {
  return {
    body: { file: file as unknown as string },
    bodySerializer: () => {
      const form = new FormData();
      form.append("file", file);
      return form;
    },
  };
}

/** Lets the browser save a file that the backend made. */
export function saveFile(content: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(content);
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
}

"use client";

import { API_URL } from "@/lib/env";

import { type Query, useQuery } from "./query";
import type { components } from "./schema";

export type Health = components["schemas"]["Health"];

/** Backend and database status. A broken database answers 503 with the same fields. */
export function useHealth(): Query<Health> {
  return useQuery("/health", async () => {
    const response = await fetch(`${API_URL}/health`);
    return (await response.json()) as Health;
  });
}

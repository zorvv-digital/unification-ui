"use client";

import { API_URL } from "@/lib/env";

import { type Query, useQuery } from "./query";
import type { Schemas } from "./client";

export type Health = Schemas["Health"];

/** Backend and database status. A broken database answers 503 with the same fields. */
export function useHealth(): Query<Health> {
  return useQuery("/health", async () => {
    const response = await fetch(`${API_URL}/health`);
    return (await response.json()) as Health;
  });
}

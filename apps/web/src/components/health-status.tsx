"use client";

import { useHealth } from "@/lib/api/health";

export function HealthStatus() {
  const { data, loading, error } = useHealth();
  if (loading) return <p>Checking the API…</p>;
  if (error || !data) return <p role="alert">{error?.message}</p>;
  return (
    <p>
      API: {data.status} · Database: {data.database}
    </p>
  );
}

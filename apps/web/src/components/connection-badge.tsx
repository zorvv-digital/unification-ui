"use client";

import { useLiveUpdates } from "@/lib/realtime/use-live-updates";

export function ConnectionBadge({ workspaceId }: { workspaceId: string }) {
  const status = useLiveUpdates(workspaceId);
  return (
    <span role="status" className="text-sm text-muted-foreground">
      {status === "live" ? "Live" : "Reconnecting…"}
    </span>
  );
}

import { AppShell } from "@/components/app-shell";
import { HealthStatus } from "@/components/health-status";

export default function Home() {
  return (
    <AppShell>
      <HealthStatus />
    </AppShell>
  );
}

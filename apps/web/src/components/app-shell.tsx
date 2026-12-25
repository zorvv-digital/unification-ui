import type { ReactNode } from "react";

/** Placeholder frame. The team designs the real one (setup-foundation 6.3). */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-dvh">
      <aside aria-label="Menu" className="hidden w-56 border-r md:block" />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center border-b px-4">Unified Platform</header>
        <main className="flex-1 p-4">{children}</main>
      </div>
    </div>
  );
}

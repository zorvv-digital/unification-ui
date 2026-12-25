import { defineConfig } from "@playwright/test";

/** Needs the whole app running: `docker compose up`, or both apps started directly. */
export default defineConfig({
  testDir: "e2e",
  use: { baseURL: process.env.WEB_URL ?? "http://localhost:3000" },
  reporter: process.env.CI ? "github" : "list",
});

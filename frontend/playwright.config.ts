import { defineConfig } from "@playwright/test";

const baseURL = process.env.LABVIRTUAL_E2E_BASE_URL ?? "http://127.0.0.1:15173";

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
});

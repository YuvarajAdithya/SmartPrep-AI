import { defineConfig } from "@playwright/test";
const runtimeUrl = process.env.SMARTPREP_BASE_URL;
const devUrl = `http://127.0.0.1:${process.env.SMARTPREP_DEV_PORT ?? 5173}`;
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  use: {
    baseURL: runtimeUrl ?? devUrl,
    browserName: "chromium",
    trace: "retain-on-failure",
  },
  webServer: runtimeUrl ? undefined : {
    command: "npm run dev",
    url: devUrl,
    reuseExistingServer: !process.env.CI,
  },
});

import { defineConfig } from "@playwright/test";
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../../", import.meta.url));
const localPython = resolve(
  root,
  process.platform === "win32"
    ? ".venv/Scripts/python.exe"
    : ".venv/bin/python",
);
const python =
  process.env.AGENT_PYTHON ||
  (existsSync(localPython) ? localPython : "python");
const database = join(
  mkdtempSync(join(tmpdir(), "agent-os-e2e-")),
  "journal.sqlite3",
).replaceAll("\\", "/");
const projects = ["desktop", "mobile"].flatMap((device) =>
  (["light", "dark"] as const).map((colorScheme) => ({
    name: device + "-" + colorScheme,
    use: {
      viewport:
        device === "desktop"
          ? { width: 1280, height: 800 }
          : { width: 390, height: 844 },
      colorScheme,
    },
  })),
);
export default defineConfig({
  testDir: "./e2e",
  projects,
  workers: 2,
  retries: 0,
  timeout: 90000,
  expect: { timeout: 25000 },
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4186",
    channel: process.env.PLAYWRIGHT_CHANNEL,
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command:
        '"' +
        python +
        '" -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8186',
      cwd: root,
      url: "http://127.0.0.1:8186/v1/session",
      timeout: 120000,
      env: {
        AGENT_POLICY: "mock",
        AGENT_SANDBOX: "fixture",
        AGENT_TRAINER: "offline",
        AGENT_TENANT_KEYS: "{}",
        DATABASE_URL: "sqlite+aiosqlite:///" + database,
      },
    },
    {
      command: "node node_modules/vite/bin/vite.js --port 4186 --strictPort",
      url: "http://127.0.0.1:4186",
      env: { AGENT_API_URL: "http://127.0.0.1:8186" },
      timeout: 120000,
    },
  ],
});

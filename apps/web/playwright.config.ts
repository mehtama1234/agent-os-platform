import { defineConfig } from "@playwright/test";
import { existsSync, mkdtempSync } from "node:fs";
import { freemem, tmpdir } from "node:os";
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
const baseProjectNames = projects.map(({ name }) => name);
const governanceModes = [
  { device: "desktop", scheme: "light", viewport: { width: 1280, height: 800 } },
  { device: "desktop", scheme: "dark", viewport: { width: 1280, height: 800 } },
  { device: "mobile", scheme: "light", viewport: { width: 390, height: 844 } },
  { device: "mobile", scheme: "dark", viewport: { width: 390, height: 844 } },
];
const governanceProjects = governanceModes.map((mode, index) => ({
  name: `governance-lifecycle-${mode.device}-${mode.scheme}`,
  testMatch: ["**/governance.spec.ts", "**/source-family-governance.spec.ts"],
  // The local fixture uses SQLite; grant and source-family withdrawals fan out
  // across product stores, so run these UI flows after workspace E2E to avoid
  // artificial single-writer contention with concurrent workspace fixtures.
  dependencies: index === 0
    ? baseProjectNames
    : [`governance-lifecycle-${governanceModes[index - 1].device}-${governanceModes[index - 1].scheme}`],
  workers: 1,
  use: {
    viewport: mode.viewport,
    colorScheme: mode.scheme,
  },
}));
export default defineConfig({
  testDir: "./e2e",
  projects: [
    ...projects.map((project) => ({
      ...project,
      testIgnore: ["**/governance.spec.ts", "**/source-family-governance.spec.ts"],
    })),
    ...governanceProjects,
  ],
  workers: freemem() < 2 * 1024 ** 3 ? 1 : 2,
  retries: 1,
  timeout: 90000,
  expect: { timeout: 25000 },
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4186",
    extraHTTPHeaders: { Authorization: "Bearer e2e-demo" },
    channel: process.env.PLAYWRIGHT_CHANNEL,
    launchOptions: { args: ["--disable-dev-shm-usage"] },
    trace: "retain-on-failure",
  },
  webServer: {
    command: '"' + python + '" -m apps.web.e2e.serve',
    cwd: root,
    url: "http://127.0.0.1:4186/",
    timeout: 300000,
    env: {
      AGENT_ENV: "test",
      AGENT_POLICY: "mock",
      AGENT_SANDBOX: "fixture",
      AGENT_TRAINER: "offline",
      AGENT_TENANT_KEYS: JSON.stringify({
        demo: { Alex: "e2e-demo", Observer: "e2e-demo-observer" },
        ...Object.fromEntries(projects.map(({ name }) => [name, { Alex: "e2e-" + name, Reviewer: "blind-" + name, Observer: "e2e-" + name + "-observer" }])),
      }),
      // Synthetic E2E tenants have an explicit policy so ForgeProof can
      // exercise its write path without weakening the hosted fail-closed gate.
      FORGEPROOF_RETENTION_DAYS: JSON.stringify({
        demo: 30,
        ...Object.fromEntries(projects.map(({ name }) => [name, 30])),
      }),
      AGENT_PURPOSE_GRANTORS: JSON.stringify({
        demo: ["Alex"],
        ...Object.fromEntries(projects.map(({ name }) => [name, ["Alex"]])),
      }),
      VAULTOPS_STUDY_REVIEWERS: JSON.stringify(Object.fromEntries(projects.map(({name}) => [name, ["Reviewer"]]))),
      VAULTOPS_RELEASE_OPERATORS: JSON.stringify(
        Object.fromEntries(projects.map(({ name }) => [name, ["Alex"]])),
      ),
      DATABASE_URL: "sqlite+aiosqlite:///" + database,
      CLOSED_LOOP_DB: database.replace("journal.sqlite3", "closed-loop.sqlite3"),
      FORGEPROOF_DB: database.replace("journal.sqlite3", "forgeproof.sqlite3"),
      FAST_LOOP_DB: database.replace("journal.sqlite3", "fast-loop.sqlite3"),
    },
  },
});

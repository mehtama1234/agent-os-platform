import { test, expect } from "@playwright/test";

test("ADR-008/009/010/011 panels render cleanly and Closed-Loop presets persist", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("request", (r) => {
    if (!["127.0.0.1", "localhost"].includes(new URL(r.url()).hostname)) {
      errors.push("External request: " + r.url());
    }
  });

  await page.setExtraHTTPHeaders({
    Authorization: "Bearer e2e-" + info.project.name,
  });
  await page.goto("/workspace");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  // 1. Verify VaultOps WriteRecovery (ADR-008)
  await page.getByRole("button", { name: "VaultOps", exact: false }).click();
  const writeRecoveryDetails = page
    .locator("details")
    .filter({ hasText: "Live Write & Chaos Recovery Queue (ADR-008)" });
  await expect(writeRecoveryDetails).toBeVisible();
  if ((await writeRecoveryDetails.getAttribute("open")) === null) {
    await writeRecoveryDetails
      .getByText("Live Write & Chaos Recovery Queue (ADR-008)")
      .click();
  }
  await expect(
    writeRecoveryDetails.getByRole("heading", {
      name: "Live Write & Chaos Recovery Queue",
    }),
  ).toBeVisible();

  // 2. Verify CiteDesk CiteDeskPilot (ADR-010)
  await page.getByRole("button", { name: "CiteDesk", exact: false }).click();
  await expect(
    page.getByRole("heading", { name: "Split-Pane Evidence Dossier" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Governing Policy As-Of Case Date" }),
  ).toBeVisible();

  // 3. Verify ScottyStudio TitoGateway (ADR-009) and ClosedLoop (ADR-011)
  await page
    .getByRole("button", { name: "ScottyStudio", exact: false })
    .click();
  await expect(
    page.getByRole("heading", {
      name: "TITO Gateway & Contextual Policy Learner",
    }),
  ).toBeVisible();

  const closedLoopDetails = page
    .locator("details")
    .filter({ hasText: "Cross-Product Closed-Loop Pipeline (ADR-011)" });
  await expect(closedLoopDetails).toBeVisible();
  if ((await closedLoopDetails.getAttribute("open")) === null) {
    await closedLoopDetails
      .getByText("Cross-Product Closed-Loop Pipeline (ADR-011)")
      .click();
  }

  const closedLoop = closedLoopDetails.getByLabel(
    "ADR-011 Cross-Product Closed-Loop Pipeline",
  );
  await expect(
    closedLoop.getByRole("heading", {
      name: "Cross-Product Closed-Loop Pipeline",
    }),
  ).toBeVisible();

  // Authenticated tenant is isolated per Playwright project (ADR-012)
  await expect(closedLoop.getByLabel("Tenant ID")).toHaveValue(
    info.project.name,
  );

  // Run Preset A: May 2026 Blocked Case ($60 > $50 cap)
  await closedLoop
    .getByRole("button", { name: "Preset A: May 2026 Blocked Case" })
    .click();

  const stage1 = closedLoop.getByLabel("Stage 1: CiteDesk Provenance");
  const stage2 = closedLoop.getByLabel("Stage 2: VaultOps Write-Recovery");
  const stage3 = closedLoop.getByLabel("Stage 3: TITO Gateway");
  const stage4 = closedLoop.getByLabel("Stage 4: ScottyStudio Contextual RL");
  const history = closedLoop.getByLabel("Persistent Cycle History");

  await expect(stage1.getByText("refund_policy_v1")).toBeVisible();
  await expect(stage1.getByText("$50.00")).toBeVisible();
  await expect(stage2.getByText("blocked").first()).toBeVisible();
  await expect(stage2.getByText("$0.00")).toBeVisible();
  await expect(stage3.getByText("extends_prev_turn")).toBeVisible();
  await expect(stage3.getByText(/KV Cache Hit \d+\.\d%/)).toBeVisible();
  await expect(stage4.getByText(/Holdout MCC -?\d+\.\d{3}/)).toBeVisible();

  await expect(
    history.getByRole("heading", { name: "Persistent Cycle History (1)" }),
  ).toBeVisible();
  await expect(history.locator("tbody tr")).toHaveCount(1);

  // Run Preset B: Aug 2026 Chaos + Duplicate Case ($60 <= $75 cap, confirmed once)
  await closedLoop
    .getByRole("button", { name: "Preset B: Aug 2026 Chaos + Duplicate Case" })
    .click();

  await expect(stage1.getByText("refund_policy_v2")).toBeVisible();
  await expect(stage1.getByText("$75.00")).toBeVisible();
  await expect(stage2.getByText("confirmed").first()).toBeVisible();
  await expect(stage2.getByText("$60.00")).toBeVisible();
  await expect(stage3.getByText("extends_prev_turn")).toBeVisible();
  await expect(stage3.getByText(/KV Cache Hit \d+\.\d%/)).toBeVisible();
  await expect(stage4.getByText(/Holdout MCC -?\d+\.\d{3}/)).toBeVisible();

  await expect(
    history.getByRole("heading", { name: "Persistent Cycle History (2)" }),
  ).toBeVisible();
  await expect(history.locator("tbody tr")).toHaveCount(2);
  await expect(history.getByText("refund_policy_v1")).toBeVisible();
  await expect(history.getByText("refund_policy_v2")).toBeVisible();

  // Verify Refresh button reloads persisted SQLite history
  await history.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(
    history.getByRole("heading", { name: "Persistent Cycle History (2)" }),
  ).toBeVisible();
  await expect(history.locator("tbody tr")).toHaveCount(2);

  // Verify responsive layout (no horizontal scroll overflow)
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

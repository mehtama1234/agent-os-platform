import { test, expect } from "@playwright/test";

test("ADR-261 Signal-Desk Console v2: TrustStatusBar, CommandPalette, and ReliabilityGauges E2E", async ({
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

  // ADR-012 per-project tenant isolation
  await page.setExtraHTTPHeaders({
    Authorization: "Bearer e2e-" + info.project.name,
  });

  await page.goto("/workspace");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  // 1. Persistent TrustStatusBar
  const trustBar = page.locator(
    'section[aria-label="Global Trust and Governance Status"]',
  );
  await expect(trustBar).toBeVisible();
  await expect(trustBar).toContainText(info.project.name);
  await expect(trustBar).toContainText("fail-closed");
  await expect(trustBar).toContainText("M4/M5");

  // 2. Open CommandPalette via trigger button, filter to ScottyStudio, navigate with Enter
  await page.getByRole("button", { name: "Open command palette" }).click();
  const paletteDialog = page.getByRole("dialog", { name: "Command Palette" });
  await expect(paletteDialog).toBeVisible();

  const filterInput = paletteDialog.locator('[aria-label="Filter commands"]');
  await expect(filterInput).toBeVisible();
  await filterInput.fill("ScottyStudio");
  await filterInput.press("Enter");

  await expect(paletteDialog).toBeHidden();
  await expect(
    page.getByRole("heading", { level: 1, name: "ScottyStudio" }),
  ).toBeVisible();

  // 3. Zero-dependency inline SVG ReliabilityGauges + honesty caption inside ScottyStudio
  const gaugesSection = page.locator(
    'section[aria-label="Reliability and Telemetry Gauges"]',
  );
  await expect(gaugesSection).toBeVisible();
  await expect(gaugesSection.locator("svg").first()).toBeVisible();
  await expect(gaugesSection).toContainText("not_established");

  // 4. Re-open CommandPalette via Control+k and close via Escape
  await page.keyboard.press("Control+k");
  await expect(paletteDialog).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(paletteDialog).toBeHidden();

  // 5. Responsive layout check + zero console/page/external errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

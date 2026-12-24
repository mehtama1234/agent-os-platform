import { expect, test, type Page } from "@playwright/test";

/* Guide smoke: each page at 1440 and 390 wide renders with 0 console errors and no horizontal
   scroll, and the model page shows real loading, error+retry, empty and populated states. */

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-light", "widths are set inside the test");
});

function watchErrors(page: Page) {
  const errors: string[] = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(e.message));
  return errors;
}

for (const width of [1440, 390]) {
  for (const path of ["/guide", "/guide/evidence"]) {
    test(`${path} at ${width}px renders cleanly`, async ({ page }) => {
      const errors = watchErrors(page);
      await page.setViewportSize({ width, height: 900 });
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      if (path === "/guide") {
        await expect(page.locator("[data-state=populated]")).toBeVisible();
        await expect(page.getByRole("img", { name: /Isometric scale model/ })).toBeVisible();
        await expect(page.getByRole("img", { name: /Title block DWG AOS-Guide-01/ })).toBeVisible();
      }
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      await page.keyboard.press("Tab");
      await expect(page.locator(":focus-visible")).toHaveCSS("outline-width", "2px");
      expect(errors).toEqual([]);
    });
  }
}

test("model page shows loading, error with retry, empty and populated states", async ({ page }) => {
  let mode: "hold" | "fail" | "pass" = "hold";
  let release = () => {};
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/v1/platform/slo*", async (route) => {
    if (mode === "hold") { await held; return route.continue(); }
    if (mode === "fail") { mode = "pass"; return route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) }); }
    return route.continue();
  });
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/guide");
  await expect(page.locator("[data-state=loading]").first()).toBeVisible();
  release();
  await expect(page.locator("[data-state=populated]")).toBeVisible();

  mode = "fail";
  await page.getByRole("button", { name: "Refresh readings" }).click();
  const alert = page.locator("[data-state=error]");
  await expect(alert).toBeVisible();
  await expect(alert).toContainText("HTTP 503");
  await alert.getByRole("button", { name: "Retry" }).click();
  await expect(page.locator("[data-state=populated]")).toBeVisible();

  /* empty: a real request to the API with an empty telemetry snapshot */
  await page.unroute("**/v1/platform/slo*");
  await page.route("**/v1/platform/slo*", async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    await route.fulfill({ response, json: { ...body, request_count: 0, server_error_count: 0, server_error_rate: 0, mean_duration_ms: 0 } });
  });
  await page.getByLabel("Telemetry window").selectOption("1");
  await expect(page.locator("[data-state=empty]")).toContainText("No requests recorded");
  await expect(page.getByText("— · not wired").first()).toBeVisible();
});

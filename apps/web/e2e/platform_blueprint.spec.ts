import { expect, test, type Page } from "@playwright/test";

/* ADR-270: Platform Blueprint (/platform) E2E smoke across desktop (1440px) and mobile (390px).
   Verifies interactive 4-Plane × 4-Product blueprint, Depth Inspector Sheet, live telemetry,
   69-op hosted gate honesty disclosure, zero horizontal overflow, and zero console/page/external errors. */

test.beforeEach(({}, testInfo) => {
  test.skip(testInfo.project.name !== "desktop-light", "viewports are parameterized inside the test");
});

function watchDiagnostics(page: Page) {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const externalRequests: string[] = [];

  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => {
    pageErrors.push(err.message);
  });
  page.on("request", (req) => {
    const { hostname } = new URL(req.url());
    if (hostname !== "127.0.0.1" && hostname !== "localhost") {
      externalRequests.push(req.url());
    }
  });

  return { consoleErrors, pageErrors, externalRequests };
}

for (const width of [1440, 390]) {
  test(`/platform at ${width}px renders interactive blueprint and depth inspector cleanly`, async ({ page }) => {
    const diag = watchDiagnostics(page);
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/platform");

    // Heading, title block, and interactive isometric SVG
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByRole("img", { name: /Title block DWG AOS-PLT-01/ })).toBeVisible();
    await expect(
      page.getByRole("img", { name: "Interactive 4-Plane and 4-Product Platform Blueprint" }),
    ).toBeVisible();

    // Live API readings populated (healthz / readyz)
    const populated = page.locator("[data-state=populated]");
    await expect(populated).toBeVisible();
    await expect(populated).toContainText(/healthz:/i);
    await expect(populated).toContainText(/readyz:/i);

    // Depth Inspector Sheet
    const inspector = page.getByLabel("Selected Architecture Depth Sheet");
    await expect(inspector).toBeVisible();

    // Click Plane 3 · Self-Improving Flywheel tab and verify ADR-265 & ADR-266
    const plane3Tab = page.getByRole("tab", { name: "Plane 3 · Self-Improving Flywheel" });
    await plane3Tab.click();
    await expect(plane3Tab).toHaveAttribute("aria-selected", "true");
    await expect(inspector).toContainText("ADR-265");
    await expect(inspector).toContainText("pivot_guard.py");
    await expect(inspector).toContainText("ADR-266");
    await expect(inspector).toContainText("dual_ledger.py");

    // Click P1 · ForgeProof tab and verify ForgeProof workspace link
    const forgeproofTab = page.getByRole("tab", { name: "P1 · ForgeProof" });
    await forgeproofTab.click();
    await expect(forgeproofTab).toHaveAttribute("aria-selected", "true");
    const workspaceLink = inspector.getByRole("link", { name: /ForgeProof/i });
    await expect(workspaceLink).toBeVisible();
    await expect(workspaceLink).toHaveAttribute("href", "/workspace?product=forgeproof");

    // 69 held ops honesty disclosure
    await expect(page.getByText(/69 of 101 ops held/i).first()).toBeVisible();

    // Section 4 — Verified Swarm Runtime Proof Sheet (DWG AOS-SWM-01)
    const swarmProofSection = page.locator('section[aria-labelledby="plt-swarm-proof"]');
    await expect(swarmProofSection).toBeVisible();
    await expect(
      swarmProofSection.getByRole("img", { name: /Title block DWG AOS-SWM-01/ }),
    ).toBeVisible();
    await expect(swarmProofSection).toContainText("3 / 3 Deterministic Swarm Scenarios Verified");
    await expect(swarmProofSection).toContainText("repository_local_only");

    const scenarioCards = swarmProofSection.locator("[data-scenario-id]");
    await expect(scenarioCards).toHaveCount(3);
    for (let i = 0; i < 3; i += 1) {
      await expect(scenarioCards.nth(i)).toBeVisible();
      await expect(scenarioCards.nth(i)).toContainText(/bundle_sha256/i);
    }

    const controlPlaneLink = swarmProofSection.getByRole("link", {
      name: /Open Swarm Governance Control Plane/i,
    });
    await expect(controlPlaneLink).toBeVisible();
    await expect(controlPlaneLink).toHaveAttribute("href", "/workspace?product=scottystudio");

    const simulatorLink = swarmProofSection.getByRole("link", {
      name: /Open Zero-GPU Swarm Simulator/i,
    });
    await expect(simulatorLink).toBeVisible();
    await expect(simulatorLink).toHaveAttribute("href", "/library?tab=playground");

    // Zero horizontal overflow
    const hasNoOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    );
    expect(hasNoOverflow).toBe(true);

    // Zero console, page, or external errors
    expect(diag.consoleErrors).toEqual([]);
    expect(diag.pageErrors).toEqual([]);
    expect(diag.externalRequests).toEqual([]);
  });
}

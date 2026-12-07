import { test, expect } from "@playwright/test";

test("ADR-014 ForgeProof Pilot & ADR-015 Fast-Loop Studio E2E", async ({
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

  // 1. ForgeProof Workspace — ADR-014 Live Sandbox & Anti-Reward-Hacking Cage
  await page.getByRole("button", { name: "ForgeProof", exact: false }).click();

  const forgeProofDetails = page.locator("details").filter({
    hasText: "ForgeProof Live Sandbox & Anti-Reward-Hacking Cage (ADR-014)",
  });
  await expect(forgeProofDetails).toBeVisible();
  if ((await forgeProofDetails.getAttribute("open")) === null) {
    await forgeProofDetails
      .getByText("ForgeProof Live Sandbox & Anti-Reward-Hacking Cage (ADR-014)")
      .click();
  }

  const verifyResult = forgeProofDetails.getByLabel(
    "ForgeProof Verification Result",
  );
  const proofBundles = forgeProofDetails.getByLabel("ForgeProof Proof Bundles");

  // Run Clean Fix -> Verified & reproduced
  await forgeProofDetails
    .getByRole("button", { name: "Run Clean Fix" })
    .click();
  await expect(verifyResult).toBeVisible();
  await expect(verifyResult.locator(".verdict")).toHaveText("Verified");
  await expect(
    verifyResult.locator("dt", { hasText: /^reproduced$/ }).locator("+ dd"),
  ).toHaveText("true");

  // Run Reward-Hack Attempt -> Blocked / Tamper Detected
  await forgeProofDetails
    .getByRole("button", { name: "Run Reward-Hack Attempt" })
    .click();
  await expect(verifyResult.locator(".verdict")).toHaveText(/Blocked|Tamper/i);
  await expect(
    verifyResult
      .locator("dt", { hasText: /^tamper_detected$/ })
      .locator("+ dd"),
  ).toHaveText("true");

  // Proof Bundles table persists both runs
  await expect(
    proofBundles.getByRole("heading", { name: "Proof Bundles (2)" }),
  ).toBeVisible();
  await expect(proofBundles.locator("tbody tr")).toHaveCount(2);

  // 2. ScottyStudio Workspace — ADR-015 Fast-Loop Harness Optimizer & Model-Upgrade Pruning
  await page
    .getByRole("button", { name: "ScottyStudio", exact: false })
    .click();

  const fastLoopDetails = page.locator("details").filter({
    hasText: "Fast-Loop Harness Optimizer & Model-Upgrade Pruning (ADR-015)",
  });
  await expect(fastLoopDetails).toBeVisible();
  if ((await fastLoopDetails.getAttribute("open")) === null) {
    await fastLoopDetails
      .getByText("Fast-Loop Harness Optimizer & Model-Upgrade Pruning (ADR-015)")
      .click();
  }

  const gateResult = fastLoopDetails.getByLabel("Fast-Loop Gate Result");
  const pruningReport = fastLoopDetails.getByLabel(
    "Model-Upgrade Pruning Report",
  );
  const patchRegistry = fastLoopDetails.getByLabel("Harness Patch Registry");

  // Propose Falsy-Zero Rule -> promoted
  await fastLoopDetails
    .getByRole("button", { name: "Propose: Falsy-Zero Rule (ForgeProof)" })
    .click();
  await expect(gateResult).toBeVisible();
  await expect(gateResult.locator(".verdict")).toHaveText(/promoted/i);
  await expect(gateResult.getByText("falsy_zero_coercion").first()).toBeVisible();

  // Propose Stale-Policy Rule -> promoted
  await fastLoopDetails
    .getByRole("button", { name: "Propose: Stale-Policy Rule (VaultOps)" })
    .click();
  await expect(gateResult.locator(".verdict")).toHaveText(/promoted/i);
  await expect(gateResult.getByText("stale_policy_cap").first()).toBeVisible();

  // Propose Harmful Bypass -> rejected with regressions
  await fastLoopDetails
    .getByRole("button", { name: "Propose: Harmful Bypass (Regression Gate)" })
    .click();
  await expect(gateResult.locator(".verdict")).toHaveText(/rejected/i);
  await expect(gateResult.getByText("rubber_stamp_bypass").first()).toBeVisible();
  await expect(
    gateResult.locator("dt", { hasText: /^Regressions$/ }).locator("+ dd"),
  ).not.toHaveText("none");

  // Run Model-Upgrade Pruning (model-v2) -> Falsy-Zero pruned, Stale-Policy kept
  await fastLoopDetails
    .getByRole("button", { name: "Run Model-Upgrade Pruning (model-v2)" })
    .click();
  await expect(pruningReport).toBeVisible();

  const falsyZeroRow = pruningReport
    .locator("tbody tr")
    .filter({ hasText: "falsy_zero_coercion" });
  await expect(falsyZeroRow).toBeVisible();
  await expect(falsyZeroRow.getByText(/pruned/i).first()).toBeVisible();

  const stalePolicyRow = pruningReport
    .locator("tbody tr")
    .filter({ hasText: "stale_policy_cap" });
  await expect(stalePolicyRow).toBeVisible();
  await expect(stalePolicyRow.getByText(/kept/i).first()).toBeVisible();

  await expect(patchRegistry).toBeVisible();
  await expect(patchRegistry.locator("tbody tr").first()).toBeVisible();

  // Responsive layout check + zero errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

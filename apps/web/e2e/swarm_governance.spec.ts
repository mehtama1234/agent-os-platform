import { test, expect } from "@playwright/test";

test("ADR-273 Swarm Governance Control Plane: Pivot Guard, Single-Writer Topology & Dual-Ledger E2E", async ({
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

  await page.goto("/workspace?product=scottystudio");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  await expect(
    page.getByRole("heading", { level: 1, name: "ScottyStudio" }),
  ).toBeVisible();

  // 1. Open Swarm Governance Control Plane (ADR-265/266)
  const summary = page.locator("summary", {
    hasText: "Swarm Governance Control Plane (ADR-265/266)",
  });
  await expect(summary).toBeVisible();
  await summary.click();

  const panel = page.locator('section[aria-label="Swarm Governance Control Plane"]');
  await expect(panel).toBeVisible();
  await expect(panel).toContainText(
    "repository_local_only · deterministic client-side mirror of packages/plane3_flywheel/{pivot_guard,dual_ledger}.py",
  );

  // Verify tablist exists
  const tablist = panel.getByRole("tablist", {
    name: "Swarm Governance Controls",
  });
  await expect(tablist).toBeVisible();

  // 2. Tab A: Anti-Rerun Pivot Guard (ADR-265)
  const logRerunBtn = panel.getByRole("button", {
    name: "Log Stalled Rerun (Recipe A)",
  });
  await expect(logRerunBtn).toBeVisible();

  // After 2 stalled reruns, 3rd click triggers FORCE_STRUCTURAL_PIVOT
  await logRerunBtn.click();
  await logRerunBtn.click();
  await logRerunBtn.click();

  await expect(panel).toContainText("FORCE_STRUCTURAL_PIVOT");
  await expect(panel).toContainText("fresh_context_required: true");
  await expect(logRerunBtn).toBeDisabled();

  // Structural pivot clears stall and lowers rerun:pivot ratio
  const pivotBtn = panel.getByRole("button", {
    name: "Execute Structural Pivot (Recipe B)",
  });
  await pivotBtn.click();
  await expect(panel).toContainText("fresh_context_required: false");
  await expect(panel).toContainText("1.50");

  // 3. Tab B: Single-Writer Topology Guard (ADR-266)
  const singleWriterTab = tablist.getByRole("tab", {
    name: "Single-Writer Topology Guard (ADR-266)",
  });
  await singleWriterTab.click();
  await expect(singleWriterTab).toHaveAttribute("aria-selected", "true");

  await panel
    .getByRole("button", { name: "Acquire Writer Lease (Agent-1)" })
    .click();
  await expect(panel).toContainText("Agent-1");

  await panel
    .getByRole("button", { name: "Attempt 2nd Writer (Agent-2)" })
    .click();
  await expect(panel).toContainText("BLOCKED: Parallel-Writer Swarm Forbidden");

  await panel
    .getByRole("button", { name: "Add Read-Only Researcher" })
    .click();
  await expect(panel).toContainText("Researcher-1");

  await panel
    .getByRole("button", { name: "Test Contaminated Reviewer" })
    .click();
  await expect(panel).toContainText("BLOCKED: Clean-Context Reviewer Required");

  // 4. Tab C: Dual-Ledger Orchestrator (ADR-266)
  const dualLedgerTab = tablist.getByRole("tab", {
    name: "Dual-Ledger Orchestrator (ADR-266)",
  });
  await dualLedgerTab.click();
  await expect(dualLedgerTab).toHaveAttribute("aria-selected", "true");

  await panel
    .getByRole("button", { name: "Promote Guess with SHA-256 Proof" })
    .click();
  await expect(panel).toContainText(
    "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  );

  await panel
    .getByRole("button", { name: "Trigger Outer-Loop Replan" })
    .click();
  await expect(panel).toContainText("v2");
  await expect(panel).toContainText("stall_count: 0");
  await expect(panel).toContainText("replan_required: false");

  // 5. Responsive layout check (zero horizontal overflow) + zero console/page/external errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

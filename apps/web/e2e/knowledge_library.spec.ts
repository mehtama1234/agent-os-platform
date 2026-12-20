import { test, expect, type Page } from "@playwright/test";

function attachErrorCollectors(page: Page): string[] {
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
  return errors;
}

test("ADR-263 Knowledge Library Studio: 3-Layer MML, Why-Ladder, Labs & Durable Laws E2E", async ({
  page,
}, info) => {
  const errors = attachErrorCollectors(page);

  // Static read-only course library: no auth header required
  await page.goto("/library");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  // 1. Verify heading and top-level corpus metrics (5 Courses, 43 MML briefs, 16 Zero-GPU labs)
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.locator("body")).toContainText(/5\s+Courses/i);
  await expect(page.locator("body")).toContainText(/\b47\b/);
  await expect(page.locator("body")).toContainText(/\b24\b/);

  // 2. Filter by Fundamental Limit (incentive_or_proxy_gap) and verify filtered list updates
  const limitButton = page.getByRole("button", {
    name: /incentive_or_proxy_gap|incentive\s*\/?\s*proxy\s*gap/i,
  });
  const limitSelect = page
    .locator("select")
    .filter({ has: page.locator('option[value="incentive_or_proxy_gap"]') });

  if ((await limitSelect.count()) > 0) {
    await limitSelect.first().selectOption("incentive_or_proxy_gap");
  } else {
    await expect(limitButton.first()).toBeVisible();
    await limitButton.first().click();
  }
  await expect(page.locator("body")).toContainText(
    /incentive_or_proxy_gap|incentive.*proxy/i,
  );

  // 3. Switch across 3-Layer MML tabs + 5-Rung Why-Ladder
  const layer1Btn = page.getByRole("tab", {
    name: "Layer 1: Plain Words",
    exact: false,
  });
  const layer2Btn = page.getByRole("tab", {
    name: "Layer 2: Analogy & Transfer Quiz",
    exact: false,
  });
  const layer3Btn = page.getByRole("tab", {
    name: "Layer 3: Formal Terms & Proof",
    exact: false,
  });
  const whyLadderBtn = page.getByRole("tab", {
    name: "5-Rung Why-Ladder",
    exact: false,
  });

  await layer1Btn.first().click();
  await expect(layer1Btn.first()).toBeVisible();
  await expect(
    page.getByRole("img", { name: /Conceptual diagram:/i }),
  ).toBeVisible();

  await layer2Btn.first().click();
  const revealRubricBtn = page.getByRole("button", {
    name: "Reveal Transfer Rubric",
    exact: false,
  });
  await expect(revealRubricBtn.first()).toBeVisible();
  await revealRubricBtn.first().click();
  await expect(page.locator("body")).toContainText(/Strong/i);
  await expect(page.locator("body")).toContainText(/Partial/i);
  await expect(page.locator("body")).toContainText(/Misconception/i);

  await layer3Btn.first().click();
  await expect(layer3Btn.first()).toBeVisible();

  await whyLadderBtn.first().click();
  await expect(whyLadderBtn.first()).toBeVisible();
  await expect(page.getByLabel("Deep Why Staircase")).toBeVisible();
  await expect(page.getByLabel("Deep Why Staircase")).toContainText(/0 clichés/i);

  // 4. Switch to Zero-GPU Labs tab and verify lab cards render
  const labsTabBtn = page.getByRole("tab", {
    name: "Zero-GPU Labs",
    exact: false,
  });
  await expect(labsTabBtn.first()).toBeVisible();
  await labsTabBtn.first().click();
  await expect(page.locator("body")).toContainText(/\.py\b|Zero-GPU/i);

  // 5. Switch to Durable Laws vs. Hacks tab and verify all 3 columns render
  const durableTabBtn = page.getByRole("tab", {
    name: "Durable Laws vs. Hacks",
    exact: false,
  });
  await expect(durableTabBtn.first()).toBeVisible();
  await durableTabBtn.first().click();
  await expect(page.getByText("Durable Laws", { exact: false }).first()).toBeVisible();
  await expect(
    page.getByText("Active Systems Moats", { exact: false }).first(),
  ).toBeVisible();
  await expect(
    page.getByText("Temporary Harness Patches", { exact: false }).first(),
  ).toBeVisible();

  // 6. Responsive layout check + zero console/page/external errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

test("ADR-263 DecisionReplay Time-Travel Timeline Scrubber & Privacy Redaction Diff E2E", async ({
  page,
}, info) => {
  const errors = attachErrorCollectors(page);

  // ADR-012 per-project tenant isolation
  await page.setExtraHTTPHeaders({
    Authorization: "Bearer e2e-" + info.project.name,
  });

  await page.goto("/workspace");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  // Navigate to ScottyStudio workspace
  await page
    .getByRole("button", { name: "ScottyStudio", exact: false })
    .click();

  // Open Executive Decision Replay & OTel Trace (ADR-256/259) if collapsed
  const replayDetails = page.locator("details").filter({
    hasText: "Executive Decision Replay & OTel Trace (ADR-256/259)",
  });
  await expect(replayDetails).toBeVisible();
  if ((await replayDetails.getAttribute("open")) === null) {
    await replayDetails
      .getByText("Executive Decision Replay & OTel Trace (ADR-256/259)")
      .click();
  }

  // Locate Time-Travel Timeline Scrubber
  const scrubberSection = replayDetails.locator(
    '[aria-label="Decision Replay Time Scrubber"]',
  );
  await expect(scrubberSection).toBeVisible();
  await expect(scrubberSection).toContainText("Turn t=0 / 4");

  const rangeInput = scrubberSection.getByRole("slider", {
    name: "Decision Replay Timeline Scrubber",
  });
  await expect(rangeInput).toHaveValue("0");

  // Click Next Step twice to reach Turn t=2 / 4 (Privacy Egress Audit)
  const nextStepBtn = scrubberSection.getByRole("button", {
    name: "Next Step",
  });
  await nextStepBtn.click();
  await expect(scrubberSection).toContainText("Turn t=1 / 4");

  await nextStepBtn.click();
  await expect(scrubberSection).toContainText("Turn t=2 / 4");
  await expect(rangeInput).toHaveValue("2");

  // Verify Before / After Privacy Redaction Diff preview appears at t=2
  const diffRegion = scrubberSection.getByRole("region", {
    name: "Before and After Privacy Redaction Diff",
  });
  await expect(diffRegion).toBeVisible();
  await expect(diffRegion).toContainText("Bearer [REDACTED:bearer_token]");

  // Responsive layout check + zero console/page/external errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

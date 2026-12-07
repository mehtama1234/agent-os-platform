import { test, expect } from "@playwright/test";

test("ADR-260 Full-Stack Vertical Wiring: Decision Replay & GEPA Pass^k Gate E2E", async ({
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

  // Navigate to ScottyStudio workspace
  await page
    .getByRole("button", { name: "ScottyStudio", exact: false })
    .click();

  // 1. Executive Decision Replay & OTel Trace (ADR-256/259)
  const replayDetails = page.locator("details").filter({
    hasText: "Executive Decision Replay & OTel Trace (ADR-256/259)",
  });
  await expect(replayDetails).toBeVisible();
  if ((await replayDetails.getAttribute("open")) === null) {
    await replayDetails
      .getByText("Executive Decision Replay & OTel Trace (ADR-256/259)")
      .click();
  }

  await replayDetails
    .getByRole("button", { name: "Load Live Replay" })
    .click();

  await expect(
    replayDetails.getByText("live replay · repository-local"),
  ).toBeVisible();

  const replayChainDigest = replayDetails.getByTestId("replay-chain-sha256");
  await expect(replayChainDigest).toBeVisible();
  await expect(replayChainDigest).toHaveText(/^[0-9a-f]{64}$/);

  const flamegraphCard = replayDetails.getByLabel(
    "OpenTelemetry Span Latency and KV-Cache Flamegraph",
  );
  await expect(flamegraphCard).toBeVisible();
  await expect(flamegraphCard.locator("tbody tr").first()).toBeVisible();

  // Click through links in the 5-link cryptographic decision chain inspector
  const linkGroup = replayDetails.getByRole("group", {
    name: "Cryptographic decision chain links",
  });
  const linkButtons = linkGroup.getByRole("button");
  await expect(linkButtons).toHaveCount(5);

  for (let i = 0; i < 5; i += 1) {
    const btn = linkButtons.nth(i);
    await btn.click();
    await expect(btn).toHaveAttribute("aria-pressed", "true");
    await expect(
      replayDetails.getByText(`Link ${i + 1} of 5`, { exact: true }),
    ).toBeVisible();
  }

  // 2. Fast-Loop Harness Optimizer & Model-Upgrade Pruning (ADR-015) — GEPA Pass^k Gate
  const fastLoopDetails = page.locator("details").filter({
    hasText: "Fast-Loop Harness Optimizer & Model-Upgrade Pruning (ADR-015)",
  });
  await expect(fastLoopDetails).toBeVisible();
  if ((await fastLoopDetails.getAttribute("open")) === null) {
    await fastLoopDetails
      .getByText("Fast-Loop Harness Optimizer & Model-Upgrade Pruning (ADR-015)")
      .click();
  }

  const gepaResultCard = fastLoopDetails.getByLabel(
    "GEPA Pareto Evolution Result",
  );

  // Passing candidate -> admitted
  await fastLoopDetails
    .getByRole("button", { name: "Run GEPA Pareto Evolution (Pass^k Gate)" })
    .click();
  await expect(gepaResultCard).toBeVisible();
  await expect(gepaResultCard.locator(".verdict")).toHaveText("admitted");
  await expect(
    gepaResultCard.getByText("external_m5_acceptance: not_established"),
  ).toBeVisible();

  // Low pass^k candidate -> blocked with pass_power_k_below_threshold
  await fastLoopDetails
    .getByRole("button", { name: "Test Pass^k Gate Rejection" })
    .click();
  await expect(gepaResultCard.locator(".verdict")).toHaveText("blocked");
  await expect(
    gepaResultCard.getByText("pass_power_k_below_threshold"),
  ).toBeVisible();

  // Responsive layout check + zero console/page/external errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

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

test("ADR-264 Constellation Atlas, Zero-GPU Playground & Active Mastery Studio E2E", async ({
  page,
}, info) => {
  const errors = attachErrorCollectors(page);

  await page.goto("/library");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  // Wave 1: Constellation & 3-Lens Atlas (93)
  const atlasTab = page.getByRole("tab", {
    name: "Constellation & 3-Lens Atlas",
    exact: false,
  });
  await expect(atlasTab).toBeVisible();
  await atlasTab.click();
  await expect(
    page.getByRole("img", { name: "Constellation Fundamental Limits Graph" }),
  ).toBeVisible();
  await expect(page.locator("body")).toContainText(/95/);
  await expect(page.locator("body")).toContainText(/Academia/i);
  await expect(page.locator("body")).toContainText(/Industry/i);

  const trendSearch = page.getByLabel("Search 93 Frontier trends");
  await expect(trendSearch).toBeVisible();
  await trendSearch.fill("sandbox");

  // Wave 2: Interactive Lab Playground (6)
  const playgroundTab = page.getByRole("tab", {
    name: "Interactive Lab Playground",
    exact: false,
  });
  await expect(playgroundTab).toBeVisible();
  await playgroundTab.click();

  const passKTab = page.getByRole("tab", { name: /Pass@k/i });
  await expect(passKTab).toBeVisible();
  await passKTab.click();
  await expect(page.locator("body")).toContainText(/Pass\^k/i);

  const bayesTab = page.getByRole("tab", { name: /Bayes Verifier/i });
  await bayesTab.click();
  await expect(page.locator("body")).toContainText(/Bayes/i);

  const asyncRlTab = page.getByRole("tab", { name: /Async Bounded-Staleness/i });
  await asyncRlTab.click();
  await expect(page.locator("body")).toContainText(/Utilization/i);

  const mflPivotTab = page.getByRole("tab", { name: /5× Rerun Trap/i });
  await expect(mflPivotTab).toBeVisible();
  await mflPivotTab.click();
  await expect(
    page.getByRole("img", { name: "5x Rerun Trap vs Forced-Pivot Trajectory Chart" }),
  ).toBeVisible();

  const swarmTopologyTab = page.getByRole("tab", { name: /Single-Writer vs\. Parallel Swarm/i });
  await expect(swarmTopologyTab).toBeVisible();
  await swarmTopologyTab.click();
  await expect(
    page.getByRole("img", { name: "Single-Writer vs Parallel-Writer Swarm Reliability Chart" }),
  ).toBeVisible();

  const harborTab = page.getByRole("tab", { name: /Harbor Mutation/i });
  await expect(harborTab).toBeVisible();
  await harborTab.click();
  await expect(page.locator("body")).toContainText(/Macro-MCC/i);

  const chessTab = page.getByRole("tab", { name: /Chess Observation/i });
  await expect(chessTab).toBeVisible();
  await chessTab.click();
  await expect(page.locator("body")).toContainText(/COMPACT_THRESHOLD/i);

  const prmTab = page.getByRole("tab", { name: /PRM Process Supervision/i });
  await expect(prmTab).toBeVisible();
  await prmTab.click();
  await expect(page.locator("body")).toContainText(/ORM False-Credit/i);

  const repoMapTab = page.getByRole("tab", { name: /Repo-Map Context/i });
  await expect(repoMapTab).toBeVisible();
  await repoMapTab.click();
  await expect(page.locator("body")).toContainText(/Prompt Token Reduction/i);

  // Wave 3: Active Mastery Studio
  const masteryTab = page.getByRole("tab", {
    name: "Active Mastery Studio",
    exact: false,
  });
  await expect(masteryTab).toBeVisible();
  await masteryTab.click();

  const answerBox = page.getByLabel("Your Transfer Answer");
  await expect(answerBox).toBeVisible();
  await answerBox.fill(
    "Immutable prefix prevents quadratic prefill recomputation across multi-turn trajectories.",
  );

  await page
    .getByRole("button", { name: /Reveal Rubric/i })
    .first()
    .click();
  await page.getByRole("button", { name: /^Strong$/i }).first().click();
  await expect(page.locator("body")).toContainText(/Mastery/i);

  // ADR-269 & ADR-276: 2026 SOTA Research Map (9 Pillars · 27 Subtopics)
  const sotaTab = page.getByRole("tab", {
    name: "SOTA Research Map",
    exact: false,
  });
  await expect(sotaTab).toBeVisible();
  await sotaTab.click();
  await expect(page.locator("body")).toContainText(/Research Domains Overview/i);
  await expect(page.locator("body")).toContainText(/27 Subtopics/i);
  const sotaSearch = page.getByLabel("Search SOTA topics, problems, and solutions");
  await expect(sotaSearch).toBeVisible();
  await sotaSearch.fill("Rerun Trap");
  await expect(page.locator("body")).toContainText(/5× Rerun Trap/i);

  // ADR-276 & ADR-277: CMU 11-768 Hub (23 Lectures · 4 Assignments · Deep 5-Whys)
  const cmuTab = page.getByRole("tab", {
    name: "CMU 11-768 Hub",
    exact: false,
  });
  await expect(cmuTab).toBeVisible();
  await cmuTab.click();
  await expect(page.locator("body")).toContainText(/Assignment 1/i);
  await expect(page.locator("body")).toContainText(/Assignment 3/i);
  await expect(page.locator("body")).toContainText(/All 23 Technical Lectures/i);
  await page.getByRole("button", { name: /Explore Deep 5-Whys Analysis/i }).first().click();
  await expect(page.locator("body")).toContainText(/Why It Is a Problem/i);

  // ADR-277: Whitepaper & 2.5D Visuals Studio
  const whitepaperTab = page.getByRole("tab", {
    name: "Whitepaper",
    exact: false,
  });
  await expect(whitepaperTab).toBeVisible();
  await whitepaperTab.click();
  await expect(page.locator("body")).toContainText(/From Prompts to Proof-Carrying Agent Systems/i);

  // ADR-277: Conference Deck (16 Slides)
  const deckTab = page.getByRole("tab", {
    name: "Conference Deck",
    exact: false,
  });
  await expect(deckTab).toBeVisible();
  await deckTab.click();
  await expect(page.locator("body")).toContainText(/Slide 1 \/ 16/i);

  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

test("ADR-264 DecisionReplay Visual Trace DAG & Deep-Link to /library E2E", async ({
  page,
}, info) => {
  const errors = attachErrorCollectors(page);

  await page.setExtraHTTPHeaders({
    Authorization: "Bearer e2e-" + info.project.name,
  });

  await page.goto("/workspace");
  await page
    .getByRole("button", { name: "ScottyStudio", exact: false })
    .click();

  const replayDetails = page.locator("details").filter({
    hasText: "Executive Decision Replay & OTel Trace (ADR-256/259)",
  });
  await expect(replayDetails).toBeVisible();
  if ((await replayDetails.getAttribute("open")) === null) {
    await replayDetails
      .getByText("Executive Decision Replay & OTel Trace (ADR-256/259)")
      .click();
  }

  // Wave 4: Visual Trace DAG SVG & clicking node t=2
  const dagSvg = replayDetails.getByRole("img", {
    name: "Interactive Execution Trace DAG",
  });
  await expect(dagSvg).toBeVisible();

  await dagSvg.getByRole("button", { name: "Inspect trace node t=2" }).click();
  await expect(replayDetails).toContainText("Turn t=2 / 4");
  await expect(replayDetails).toContainText("Bearer [REDACTED:bearer_token]");
  await expect(replayDetails).toContainText("tito_token_ids");

  // Verify First-Principles Concept Deep-Link points into /library
  const deepLink = replayDetails.getByRole("link", {
    name: "Open First-Principles Concept in Library",
  });
  await expect(deepLink).toBeVisible();
  const href = await deepLink.getAttribute("href");
  expect(href).toMatch(/^\/library\?/);

  // Follow deep-link and verify /library hydrates cleanly
  await deepLink.click();
  await expect(page).toHaveURL(/\/library\?/);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

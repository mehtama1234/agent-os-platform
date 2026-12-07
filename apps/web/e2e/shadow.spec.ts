import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { grantSyntheticTraining } from "./consent";

test("reconciles two imported snapshots into a read-only decision queue", async ({
  page,
}) => {
  const errors: string[] = [];
  const posts: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("request", (r) => {
    if (r.method() === "POST") posts.push(new URL(r.url()).pathname);
  });
  await page.goto("/workspace");
  await page.getByRole("button", { name: /VaultOps/ }).click();
  const source = JSON.parse(readFileSync("public/shadow/tickets.json", "utf8"));
  source.source = "Partner support snapshot";
  await page.getByLabel("Support tickets (JSON)").setInputFiles({
    name: "partner.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(source)),
  });
  await page
    .getByLabel("Billing records (JSON)")
    .setInputFiles("public/shadow/billing.json");
  await page.getByRole("button", { name: "Reconcile exports" }).click();
  await expect(page.getByText(/Partner support snapshot ·/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Needs decision (3)" }),
  ).toBeVisible();
  await page.locator("summary").filter({ hasText: "ch_401" }).click();
  await expect(page.getByText("T-41 · closed")).toBeVisible();
  await expect(page.getByText("re_401 · succeeded")).toBeVisible();
  await page.getByRole("button", { name: "Matched (1)" }).click();
  await expect(page.getByText("ch_403", { exact: true })).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(posts).toEqual(["/v1/vaultops/shadow/reconcile"]);
  await page.locator("summary").filter({ hasText: "Deployed routing" }).click();
  await page.getByRole("button", { name: "Check routing for this import" }).click();
  const served = page.getByRole("region", { name: "Deployed routing decisions" });
  await expect(served).toContainText("VaultOps rule decisions");
  await expect(served).toContainText("acme / ch_403 · matched");
  await expect(page.getByRole("button", { name: "Apply release action" })).toHaveCount(0);
  expect(posts.at(-1)).toBe("/v1/vaultops/routing/predict");
  expect(errors).toEqual([]);
});

test("records a review and preserves its reasons across reload", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto("/workspace");
  await page.getByRole("button", { name: /VaultOps/ }).click();
  for (const [file, label] of [
    ["tickets", "Support tickets (JSON)"],
    ["billing", "Billing records (JSON)"],
  ]) {
    const data = JSON.parse(
      readFileSync("public/shadow/" + file + ".json", "utf8"),
    );
    for (const row of data.records)
      row.merchant_id = "review-" + info.project.name;
    await page.getByLabel(label).setInputFiles({
      name: file + ".json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(data)),
    });
  }
  await page.getByRole("button", { name: "Reconcile exports" }).click();
  const card = page
    .locator("details.shadow-case")
    .filter({ has: page.getByText("ch_401", { exact: true }) });
  await card.locator("summary").first().click();
  await expect(card.getByLabel("Operator name")).toHaveValue("Alex");
  await card
    .getByLabel("How should VaultOps have routed this case?")
    .selectOption("review");
  await card
    .getByLabel("Reason", { exact: true })
    .fill("Awaiting confirmation from billing");
  await card.getByRole("button", { name: "Record decision" }).click();
  await expect(page.getByRole("status")).toContainText(
    "Follow-up required recorded",
  );
  await expect(
    page.getByRole("button", { name: "Needs decision (3)" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Pilot scorecard" }).click();
  await expect(page.getByText("1 of 4 cases scored")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Needs assessment (3)" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Agreed (1)" }).click();
  await expect(card.getByText("Confirmed flag.")).toBeVisible();
  await card.locator("summary").first().click();
  await expect(card.getByLabel("Operator name")).toHaveValue("Alex");
  await card
    .getByLabel("How should VaultOps have routed this case?")
    .selectOption("matched");
  await card
    .getByLabel("Decision", { exact: true })
    .selectOption("review_complete");
  await card
    .getByLabel("Reason", { exact: true })
    .fill("Confirmed one refund for both tickets");
  await card.getByRole("button", { name: "Record decision" }).click();
  await page.getByRole("button", { name: "Wrong (1)" }).click();
  await expect(card.getByText("Unnecessary flag.")).toBeVisible();
  await expect(page.getByText("1 of 4 cases scored")).toBeVisible();
  const training = await page.request.post("/v1/runs", {
    data: { tenant_id: "demo", product: "citedesk", task: "Verify the filing", clarify_first: false },
  });
  expect(training.ok()).toBe(true);
  const { run_id } = await training.json();
  await grantSyntheticTraining(page, "demo", run_id);
  await page.getByText("Compare a candidate checkpoint", { exact: true }).click();
  await page.getByLabel("Training run ID").fill(run_id);
  await page.getByRole("button", { name: "Train and compare" }).click();
  const comparison = page.getByRole("region", { name: "Checkpoint comparison" });
  await expect(comparison).toContainText("1 of 4 cases evaluated");
  await expect(comparison).toContainText("against operator judgments");
  await expect(comparison).toContainText("Only one operator routing class observed");
  await expect(comparison).toContainText("Operator matched · VaultOps rules review · candidate");
  await page.getByRole("button", { name: "Decision queue" }).click();
  await expect(
    page.getByRole("button", { name: "Needs decision (2)" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Reviewed (1)" }).click();
  await expect(card).toBeVisible();
  await page.reload();
  await page.getByRole("button", { name: "View audit trail" }).click();
  const entries = page
    .getByRole("region", { name: "Decision history" })
    .locator("article")
    .filter({ hasText: "review-" + info.project.name + " / ch_401" });
  await expect(entries).toHaveCount(2);
  await expect(entries.first()).toContainText("Confirmed one refund");
  await expect(entries.last()).toContainText("Awaiting confirmation");
  expect(errors).toEqual([]);
});

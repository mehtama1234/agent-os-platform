import { randomUUID } from "node:crypto";
import { expect, test } from "@playwright/test";

test("purpose grant lifecycle stays connected to the tenant governance API", async ({ page }) => {
  const failures: string[] = [];
  page.on("pageerror", (error) => failures.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") failures.push(message.text());
  });

  await page.goto("/workspace/governance");
  await expect(page.getByRole("heading", { name: "Governance controls" })).toBeVisible();
  await expect(page.getByText("Signed in to demo · Alex")).toBeVisible();

  const sourceRef = `e2e-governance-${crypto.randomUUID()}`;
  await page.getByLabel("Opaque source reference").fill(sourceRef);
  await page.getByLabel("Source SHA-256").fill("a".repeat(64));
  await page.getByLabel("Agreement reference").fill("synthetic:playwright-fixture");
  await page.getByLabel("Expires at").fill("2030-01-01T00:00");
  await page.getByRole("button", { name: "Create purpose grant" }).click();
  await expect(page.locator(".governance-notice")).toContainText("Purpose grant recorded.");

  const grantCard = page.locator(".governance-list article").filter({ hasText: sourceRef });
  await expect(grantCard).toContainText("evaluation · active");
  await grantCard.getByRole("button", { name: "Select for withdrawal/history" }).click();
  await page.getByLabel("Withdrawal reason").fill("Synthetic UI lifecycle verification");
  await page.getByRole("button", { name: "Withdraw grant and clean up" }).click();

  await expect(page.locator(".governance-notice")).toContainText("Grant withdrawn; inspect cleanup status and attempt history.");
  await expect(page.locator(".governance-cleanup-result")).toContainText(/Withdrawal returned HTTP 20[02]/);
  await expect(grantCard).toContainText("evaluation · withdrawn");
  await page.getByRole("button", { name: "Load cleanup attempts" }).click();
  const history = page.getByRole("region", { name: "Immutable cleanup-attempt history" });
  await expect(history).toBeVisible();
  await expect(history).toContainText("1 attempts in this snapshot");
  await expect(history.locator("article")).toHaveCount(1);
  await expect(history).toContainText("Result digest:");
  expect(failures).toEqual([]);
});

test("exact source-family authorization and withdrawal stay connected to the governance API", async ({ page }) => {
  const failures: string[] = [];
  page.on("pageerror", (error) => failures.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") failures.push(message.text());
  });

  await page.goto("/workspace/governance");
  await expect(page.getByRole("heading", { name: "Governance controls" })).toBeVisible();
  await page.getByText("Source-family registration, exact-source authorization, and withdrawal").click();

  const familyId = `e2e-family-${randomUUID()}`;
  const authorityRef = "synthetic:playwright-family-fixture";
  const authorityHash = "a".repeat(64);
  const members = ["forgeproof", "vaultops", "citedesk", "scottystudio"].map((product) => ({
    product,
    record_id: `${familyId}-${product}`,
    record_digest: "b".repeat(64),
    record_version: "e2e-v1",
  }));
  await page.getByLabel("Source-family ID").fill(familyId);
  await page.getByLabel("Owner authority reference").fill(authorityRef);
  await page.getByLabel("Authority artifact SHA-256").fill(authorityHash);
  await page.getByLabel("Immutable product members (four product records; optional two VaultOps source records)").fill(JSON.stringify(members));
  await page.getByRole("button", { name: "Register source family" }).click();
  await expect(page.locator(".governance-notice")).toContainText("Source-family owner claim recorded.");

  await page.getByLabel("Exact source bindings to authorize").fill(JSON.stringify([
    { source_ref: `${familyId}-support-export`, source_sha256: "c".repeat(64) },
    { source_ref: `${familyId}-billing-export`, source_sha256: "d".repeat(64) },
  ]));
  await page.getByRole("button", { name: "Authorize exact sources" }).click();
  await expect(page.locator(".governance-notice")).toContainText("Exact source authorization recorded.");
  await expect(page.locator(".governance-subpanel pre")).toContainText(`${familyId}-support-export`);
  await page.getByLabel("Withdrawal reason").fill("Synthetic source-family lifecycle verification");
  await page.getByRole("button", { name: "Withdraw source family and clean up" }).click();
  await expect(page.locator(".governance-notice")).toContainText("Source family withdrawn; inspect cleanup status and attempt history.");
  await expect(page.locator(".governance-cleanup-result")).toContainText(/Source-family withdrawal returned HTTP 20[02]/);
  await expect(page.locator(".governance-subpanel pre")).toContainText("withdrawn");

  await page.getByRole("button", { name: "Load cleanup attempts" }).click();
  const history = page.getByRole("region", { name: "Immutable cleanup-attempt history" });
  await expect(history).toBeVisible();
  await expect(history).toContainText("1 attempts in this snapshot");
  await expect(history.locator("article")).toHaveCount(1);
  await expect(history).toContainText("Result digest:");
  expect(failures).toEqual([]);
});

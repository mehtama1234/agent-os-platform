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

test("governance controls stay hidden from a signed-in non-grantor", async ({ page }) => {
  const protectedRequests: string[] = [];
  await page.setExtraHTTPHeaders({ Authorization: "Bearer e2e-demo-observer" });
  page.on("request", (request) => {
    const path = new URL(request.url()).pathname;
    if (path.startsWith("/v1/consents/grants") || path.startsWith("/v1/source-families")) {
      protectedRequests.push(path);
    }
  });
  const sessionResponse = page.waitForResponse(
    (response) => new URL(response.url()).pathname === "/v1/session" && response.request().method() === "GET",
  );

  await page.goto("/workspace/governance");
  await expect(page.getByRole("heading", { name: "Purpose grant authority required" })).toBeVisible();
  await expect(page.getByText("Signed in to demo · Observer, but this credential is not configured to manage governance.")).toBeVisible();
  const session = await (await sessionResponse).json();
  expect(session.can_manage_governance).toBe(false);
  await expect(page.getByRole("button", { name: "Create purpose grant" })).toHaveCount(0);
  expect(protectedRequests).toEqual([]);
});

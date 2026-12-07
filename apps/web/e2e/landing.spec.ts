import { expect, test } from "@playwright/test";

test("platform landing pages connect each product to its workspace", async ({ page }) => {
  const externalRequests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).hostname !== "127.0.0.1") externalRequests.push(request.url());
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Move from agent action to evidence/ })).toBeVisible();
  const apiMiss = await page.request.get("/v1/not-a-real-route");
  expect(apiMiss.status()).toBe(404);
  expect(apiMiss.headers()["content-type"]).toContain("application/json");
  for (const product of ["ForgeProof", "VaultOps", "CiteDesk", "ScottyStudio"]) {
    await expect(page.getByRole("link", { name: `Explore ${product}` })).toBeVisible();
  }
  await page.getByRole("link", { name: "Explore ForgeProof" }).click();
  await expect(page).toHaveURL(/\/products\/forgeproof$/);
  await expect(page.getByRole("heading", { name: "Make every change prove itself." })).toBeVisible();
  await page.getByRole("link", { name: "Open ForgeProof" }).click();
  await expect(page).toHaveURL(/\/workspace\?product=forgeproof$/);
  await expect(page.getByRole("heading", { name: "ForgeProof", exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  expect(externalRequests).toEqual([]);
});

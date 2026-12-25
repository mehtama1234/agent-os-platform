import { expect, test } from "@playwright/test";

test("platform landing pages connect each product to its workspace", async ({ page }) => {
  const externalRequests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).hostname !== "127.0.0.1") externalRequests.push(request.url());
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Move from unchecked AI actions to proof you can verify/i })).toBeVisible();
  const apiMiss = await page.request.get("/v1/not-a-real-route");
  expect(apiMiss.status()).toBe(404);
  expect(apiMiss.headers()["content-type"]).toContain("application/json");
  const products = [
    { id: "forgeproof", name: "ForgeProof", headline: "Make every change prove itself." },
    { id: "vaultops", name: "VaultOps", headline: "Keep consequential actions under review." },
    { id: "citedesk", name: "CiteDesk", headline: "Trace an answer back to its sources." },
    { id: "scottystudio", name: "ScottyStudio", headline: "Improve models from measured outcomes." },
  ];
  for (const product of products) {
    await expect(page.getByRole("link", { name: `Explore ${product.name}` })).toBeVisible();
    await page.getByRole("link", { name: `Explore ${product.name}` }).click();
    await expect(page).toHaveURL(new RegExp(`/products/${product.id}$`));
    await expect(page.getByRole("heading", { name: product.headline })).toBeVisible();
    const sessionResponse = page.waitForResponse(
      (response) => new URL(response.url()).pathname === "/v1/session" && response.request().method() === "GET",
    );
    await page.getByRole("link", { name: `Open ${product.name}` }).click();
    await expect(page).toHaveURL(new RegExp(`/workspace\\?product=${product.id}$`));
    await expect(page.getByRole("heading", { name: product.name, exact: true })).toBeVisible();
    expect((await sessionResponse).ok()).toBe(true);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (product !== products.at(-1)) await page.goto("/");
  }
  expect(externalRequests).toEqual([]);
});

test("platform landing page surfaces Research Library (/library) and Drawing Set (/guide)", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Why agents break in production/i })).toBeVisible();
  await expect(page.getByRole("link", { name: "Open Course MML Studio" })).toHaveAttribute("href", "/library?tab=briefs");
  await expect(page.getByRole("link", { name: "Open 3-Lens Frontier Atlas" })).toHaveAttribute("href", "/library?tab=atlas");
  await expect(page.getByRole("link", { name: "Launch Lab Playground" })).toHaveAttribute("href", "/library?tab=playground");
  await expect(page.getByRole("link", { name: "Open Drawing Set" })).toHaveAttribute("href", "/guide");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);

  await page.getByRole("link", { name: "Launch Lab Playground" }).click();
  await expect(page).toHaveURL(/\/library\?tab=playground$/);
  await expect(page.getByRole("tab", { name: /5× Rerun Trap/i })).toBeVisible();
});


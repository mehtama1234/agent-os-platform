import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";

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
  await page.goto("/");
  await page.getByRole("button", { name: /VaultOps/ }).click();
  const source = JSON.parse(readFileSync("public/shadow/tickets.json", "utf8"));
  source.source = "Partner support snapshot";
  await page
    .getByLabel("Support tickets (JSON)")
    .setInputFiles({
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
  expect(errors).toEqual([]);
});

import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

test("an independent reviewer adjudicates frozen evidence before comparison", async ({
  page,
}, info) => {
  test.slow();
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (entry) => {
    if (entry.type() === "error") errors.push(entry.text());
  });
  const tenant = info.project.name;
  const fixture = (name: string) =>
    JSON.parse(
      readFileSync(
        new URL("../public/shadow/" + name + ".json", import.meta.url),
        "utf8",
      ),
    );
  async function upload(label: string, name: string, data: unknown) {
    await page.getByLabel(label, { exact: true }).setInputFiles({
      name: name + ".json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(data)),
    });
  }
  async function sources() {
    await upload("Study support export", "tickets", {
      ...fixture("tickets"),
      tenant_id: tenant,
    });
    await upload("Study billing export", "billing", {
      ...fixture("billing"),
      tenant_id: tenant,
    });
  }
  async function openCoordinator() {
    await page.setExtraHTTPHeaders({ Authorization: "Bearer e2e-" + tenant });
    await page.goto("/workspace");
    await page.getByRole("button", { name: /VaultOps/ }).click();
    await page.getByRole("button", { name: "Pilot comparison" }).click();
  }
  async function selectStudy(id: string) {
    await page.getByRole("button", { name: "List studies" }).click();
    await page.getByLabel("Study", { exact: true }).selectOption(id);
  }
  await openCoordinator();
  await sources();
  await upload(
    "Study protocol and observations",
    "protocol",
    fixture("study-protocol"),
  );
  await page.getByRole("button", { name: "Enroll cohort" }).click();
  await expect(page.getByText("4 enrolled · 0 judged · open")).toBeVisible();
  await page.getByRole("button", { name: "View pilot telemetry" }).click();
  await expect(page.getByRole("region", { name: "Pilot telemetry" })).toContainText("1 enrollments");
  const id = await page.getByLabel("Study", { exact: true }).inputValue();
  await page.setExtraHTTPHeaders({ Authorization: "Bearer blind-" + tenant });
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Independent case review" }),
  ).toBeVisible();
  await expect(page.getByRole("navigation")).toHaveCount(0);
  await selectStudy(id);
  await sources();
  await page.getByRole("button", { name: "Open blinded evidence" }).click();
  const target = page
    .locator("details")
    .filter({ has: page.locator("summary", { hasText: "ch_402" }) });
  await target.locator("summary").click();
  await expect(
    target.getByText("Promised refund and closed ticket.", { exact: false }),
  ).toBeVisible();
  await expect(
    page.getByText(/synthetic-log|missed exceptions|Reconciliation findings/),
  ).toHaveCount(0);
  await target.getByRole("combobox").selectOption("review");
  await target
    .getByLabel("Evidence and rationale")
    .fill("Refund still pending at the billing cutoff.");
  await target
    .getByRole("button", { name: "Record independent judgment" })
    .click();
  await expect(page.getByText("4 enrolled · 1 judged · open")).toBeVisible();
  await openCoordinator();
  await selectStudy(id);
  await page
    .getByLabel("Reason for closing enrollment and judgments")
    .fill("Planned cutoff reached.");
  await page
    .getByRole("button", { name: "Seal judgments and compare" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Paired workflow results" }),
  ).toBeVisible();
  await expect(
    page
      .getByText(/Compared both workflows on 1 of 4 enrolled cases · 3 awaiting judgment/)
      .first(),
  ).toBeVisible();
  await expect(
    page.getByText(/VaultOps took 50s less active handling time/).first(),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

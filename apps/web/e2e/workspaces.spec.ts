import { test, expect } from "@playwright/test";

for (const product of ["ForgeProof", "VaultOps", "CiteDesk", "ScottyStudio"]) {
  test(product + " supervised fixture", async ({ page }, info) => {
    const errors: string[] = [];
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("request", (r) => {
      if (!["127.0.0.1", "localhost"].includes(new URL(r.url()).hostname))
        errors.push("External request: " + r.url());
    });
    await page.goto("/");
    await expect(page.locator("html")).toHaveAttribute(
      "data-theme",
      info.project.name.endsWith("dark") ? "dark" : "light",
    );
    await page.getByRole("button", { name: product, exact: false }).click();
    if (product === "VaultOps")
      await page.getByRole("button", { name: "Refund simulator" }).click();
    if (product === "ForgeProof") {
      await page.getByText("Skills for this run").click();
      await page.getByRole("checkbox", { name: /Scoped review/ }).check();
    }
    await page.getByRole("button", { name: "Launch run" }).click();
    await expect(
      page.getByRole("heading", { name: "Confirm scope" }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Confirm and run" }).click();
    if (product === "VaultOps") {
      const modal = page.getByRole("dialog");
      await expect(modal).toBeVisible();
      await expect(
        modal.getByRole("button", { name: "Approve once" }),
      ).toBeDisabled();
      await modal
        .getByRole("button", { name: "Approve edited amount" })
        .click();
      await expect(page.getByText("simulated · 0 → 5000 cents")).toBeVisible();
    }
    const proof = page.locator(".proof");
    await expect(
      proof.getByRole("heading", { name: "Proof bundle" }),
    ).toBeVisible({ timeout: product === "ForgeProof" ? 55000 : 25000 });
    await expect(proof.getByText("Verified", { exact: true })).toBeVisible();
    if (product === "ForgeProof")
      await expect(page.getByText(/scoped-review · [a-f0-9]{12} · Shipped skill/)).toBeVisible();
    if (product === "ForgeProof")
      await expect(
        proof.getByText("Locked regression · FAIL → PASS"),
      ).toBeVisible();
    if (product === "CiteDesk")
      await expect(proof.locator("blockquote")).toHaveCount(2);
    if (product === "ScottyStudio") {
      await expect(
        proof.getByRole("heading", { name: "Judge calibration" }),
      ).toBeVisible();
      await expect(proof.getByText("v4 · dropped")).toBeVisible();
      await page.getByRole("button", { name: "Sample 8 groups of 64" }).click();
      await expect(page.getByText(/Training completed · 8 groups · checkpoint version [1-9]/)).toBeVisible();
    }
    await page.getByText("Inspect token trace").click();
    await expect(
      page.getByText("action_loss_mask", { exact: true }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    await page.reload();
    await expect(page.locator(".proof")).toBeVisible();
    expect(errors).toEqual([]);
  });
}

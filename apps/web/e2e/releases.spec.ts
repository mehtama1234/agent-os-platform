import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { grantSyntheticTraining } from "./consent";

test("a named operator evaluates a cohort and withdraws its training source", async ({
  page,
}, info) => {
  test.slow();
  const backend = "http://127.0.0.1:4186";
  const tenant = info.project.name;
  const headers = { Authorization: "Bearer e2e-" + tenant };
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  await page.setExtraHTTPHeaders(headers);
  const post = async (path: string, data: unknown) => {
    const response = await page.request.post(backend + "/v1/" + path, {
      data,
      headers,
    });
    expect(response.ok(), await response.text()).toBe(true);
    return response.json();
  };
  const read = (name: string) => {
    const exportData = JSON.parse(
      readFileSync("public/shadow/" + name + ".json", "utf8"),
    );
    exportData.tenant_id = tenant;
    for (const row of exportData.records)
      row.merchant_id = "release-" + info.project.name;
    return exportData;
  };
  const snapshots = { tickets: read("tickets"), billing: read("billing") };
  const report = await post("vaultops/shadow/reconcile", snapshots);
  for (const item of report.cases) {
    await post("vaultops/shadow/cases/" + item.case_id + "/decisions", {
      snapshots,
      operator: "Alex",
      reason: "Checked current evidence",
      expected_revision: 0,
      evidence_hash: item.evidence_hash,
      decision: "review_complete",
      expected_disposition: item.disposition,
    });
  }
  const run = await post("runs", {
    tenant_id: tenant,
    product: "citedesk",
    task: "Read the filing",
    clarify_first: false,
  });
  await grantSyntheticTraining(page, tenant, run.run_id);
  const job = await post("rl/jobs", {
    tenant_id: tenant,
    base_model: "mock-policy-v1",
    algorithm: "sft_masked",
    source_run_ids: [run.run_id],
  });
  await page.goto("/workspace");
  await page.getByRole("button", { name: /VaultOps/ }).click();
  for (const [key, label] of [
    ["tickets", "Support tickets (JSON)"],
    ["billing", "Billing records (JSON)"],
  ] as const) {
    await page
      .getByLabel(label)
      .setInputFiles({
        name: key + ".json",
        mimeType: "application/json",
        buffer: Buffer.from(JSON.stringify(snapshots[key])),
      });
  }
  await page.getByRole("button", { name: "Reconcile exports" }).click();
  await page.locator("summary").filter({ hasText: "Deployed routing" }).click();
  await expect(page.getByText("VaultOps rules are active.")).toBeVisible();
  await page.getByLabel("Candidate job ID").fill(job.job_id);
  await page.getByRole("button", { name: "Evaluate release cohort" }).click();
  await expect(page.getByText(/Release evaluation rejected/)).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Apply release action" }),
  ).toBeDisabled();
  await page
    .getByLabel("Release action", { exact: true })
    .selectOption("revoke_source");
  await page.getByLabel("Training source run ID").fill(run.run_id);
  await page
    .getByLabel("Release change reason")
    .fill("Withdraw pilot training permission");
  await page.getByRole("button", { name: "Refresh release state" }).click();
  await page.getByRole("button", { name: "Apply release action" }).click();
  await page.locator("summary").filter({ hasText: "Release history" }).click();
  await expect(
    page
      .getByText(/revoke_source · Alex · Withdraw pilot training permission/)
      .first(),
  ).toBeVisible();
  const recorded = await page.request.get(
    backend + "/v1/rl/jobs/" + job.job_id,
    { headers },
  );
  expect((await recorded.json()).availability).toBe("revoked");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

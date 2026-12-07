import { randomUUID } from "node:crypto";
import { expect, type Page } from "@playwright/test";

const backend = "http://127.0.0.1:4186";

export async function grantSyntheticTraining(
  page: Page,
  tenantId: string,
  runId: string,
) {
  const headers = { Authorization: `Bearer e2e-${tenantId}` };
  const sourceResponse = await page.request.get(`${backend}/v1/runs/${runId}`, {
    headers,
  });
  expect(sourceResponse.ok(), await sourceResponse.text()).toBe(true);
  const source = await sourceResponse.json();
  const grantResponse = await page.request.post(`${backend}/v1/consents/grants`, {
    headers,
    data: {
      grant_id: randomUUID().replaceAll("-", ""),
      purpose: "training",
      source_ref: runId,
      source_sha256: source.training_source_sha256,
      agreement_ref: "synthetic:playwright-fixture",
      expires_at: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
    },
  });
  expect(grantResponse.status(), await grantResponse.text()).toBe(201);
}

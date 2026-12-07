import { expect, test } from "@playwright/test";

test("tenant operations displays live status and records an authorized stop", async ({ page }) => {
  const requests: { path: string; body?: Record<string, unknown> }[] = [];
  let learning = { disabled: false, updated_at: null as string | null, updated_by: null as string | null, reason: null as string | null, events: [] as unknown[] };
  const writes = { disabled: false, updated_at: null, updated_by: null, reason: null, in_flight_requests_may_finish: true, events: [] };

  await page.route("**/v1/session", (route) => route.fulfill({
    json: { tenant_id: "operations-tenant", operator: "on-call-1", can_manage_routing: true },
  }));
  await page.route("**/v1/platform/slo**", (route) => route.fulfill({
    json: {
      window_minutes: 60,
      request_count: 25,
      server_error_count: 1,
      server_error_rate: 0.04,
      mean_duration_ms: 42,
      max_duration_ms: 90,
      last_observed_minute: Math.floor(Date.now() / 60_000),
      tickets_import_age_seconds: 120,
      billing_import_age_seconds: 180,
      import_age_seconds: 180,
      review_queue_depth: 3,
      oldest_review_age_seconds: 600,
      operational_snapshot_at: new Date().toISOString(),
      alert_evaluation: { state: "unconfigured", violations: [] },
      alert_delivery: { configured: false, state: "unknown", pending_events: 0, last_delivery: "none", last_error_code: null },
    },
  }));
  await page.route("**/v1/rl/kill-switch", async (route) => {
    if (route.request().method() === "PUT") {
      const body = route.request().postDataJSON() as { disabled: boolean; reason: string };
      requests.push({ path: "/v1/rl/kill-switch", body });
      learning = { ...learning, ...body, updated_at: new Date().toISOString(), updated_by: "on-call-1" };
    }
    await route.fulfill({ json: learning });
  });
  await page.route("**/v1/vaultops/writes/kill-switch", async (route) => {
    if (route.request().method() === "PUT") {
      const body = route.request().postDataJSON() as { disabled: boolean; reason: string };
      requests.push({ path: "/v1/vaultops/writes/kill-switch", body });
      Object.assign(writes, body, { updated_at: new Date().toISOString(), updated_by: "on-call-1" });
    }
    await route.fulfill({ json: writes });
  });

  await page.goto("/workspace/operations");
  await expect(page.getByRole("heading", { name: "Platform operations" })).toBeVisible();
  await expect(page.getByText("Not configured", { exact: true })).toBeVisible();
  await expect(page.getByText("not hosted field-readiness evidence")).toBeVisible();
  await expect(page.getByText("3", { exact: true })).toBeVisible();

  const learningCard = page.locator(".ops-control").filter({ hasText: "Learning publication" });
  await learningCard.getByLabel("Change reason").fill("Exercise operator stop path");
  await learningCard.getByRole("button", { name: "Stop learning publication" }).click();
  await expect(learningCard.getByText("Stopped", { exact: true })).toBeVisible();
  await expect(learningCard.getByText("Exercise operator stop path")).toBeVisible();
  expect(requests).toEqual([{
    path: "/v1/rl/kill-switch",
    body: { disabled: true, reason: "Exercise operator stop path" },
  }]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

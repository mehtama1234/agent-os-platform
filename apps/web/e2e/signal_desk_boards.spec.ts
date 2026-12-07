import { test, expect } from "@playwright/test";

test("ADR-262 Signal Desk Boards: ConsentLedgerTable, ApprovalReview & ConflictPicker E2E", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("request", (r) => {
    if (!["127.0.0.1", "localhost"].includes(new URL(r.url()).hostname)) {
      errors.push("External request: " + r.url());
    }
  });

  // ADR-012 per-project tenant isolation
  await page.setExtraHTTPHeaders({
    Authorization: "Bearer e2e-" + info.project.name,
  });

  await page.goto("/workspace?product=scottystudio");
  await expect(page.locator("html")).toHaveAttribute(
    "data-theme",
    info.project.name.endsWith("dark") ? "research-dark" : "research-light",
  );

  await expect(
    page.getByRole("heading", { level: 1, name: "ScottyStudio" }),
  ).toBeVisible();

  // 1. Details summary and mounted SignalDeskBoards section
  const summary = page.locator("summary", {
    hasText: "Signal Desk Governance, Approval & Conflict Boards (ADR-262)",
  });
  await expect(summary).toBeVisible();

  const boardsSection = page.locator(
    'section[aria-label="Signal Desk Governance, Approval and Conflict Boards"]',
  );
  await expect(boardsSection).toBeVisible();

  // 2. Honesty banner & StatusTag posture badges
  await expect(boardsSection).toContainText(
    "Signal Desk UI (86c6dbc7) Operator Boards — Repository / Synthetic Preview; hosted routes remain fail-closed (503) and external M4/M5 gates remain open.",
  );
  await expect(boardsSection).toContainText("M4/M5: External Gates Open");
  await expect(boardsSection).toContainText(
    "Hosted Gate: 69/101 held · fail-closed",
  );

  // 3. ConsentLedgerTable rendered with grants table
  const consentTable = boardsSection.locator(".sd-clg__table");
  await expect(consentTable).toBeVisible();
  await expect(boardsSection).toContainText("Purpose Consent Ledger");

  // 4. ApprovalReview rendered with scoped diff & will/won't change boundaries
  const approvalBoard = boardsSection.locator(".sd-apr");
  await expect(approvalBoard).toBeVisible();
  await expect(approvalBoard).toContainText(
    "Tighten VaultOps automatic refund ceiling before human interrupt",
  );
  await expect(approvalBoard).toContainText(
    "Lower automatic duplicate-charge refund ceiling from $250 to $100.",
  );
  await expect(approvalBoard).toContainText(
    "Hosted fail-closed (503) route posture and external M4/M5 gate status.",
  );

  // 5. ConflictPicker rendered and interactive side-by-side resolution works
  const conflictBoard = boardsSection.locator(".sd-cfb");
  await expect(conflictBoard).toBeVisible();
  await expect(conflictBoard).toContainText("INV-4091");

  const pickButtons = conflictBoard.locator("button.sd-cfb__pick");
  expect(await pickButtons.count()).toBe(4);
  await pickButtons.nth(0).click();
  await pickButtons.nth(3).click();

  const saveConflictBtn = conflictBoard.locator("button.sd-cfb__b.is-p");
  await expect(saveConflictBtn).toBeEnabled();
  await saveConflictBtn.click();
  await expect(conflictBoard.locator(".sd-cfb__note.is-ok")).toBeVisible();

  // 6. Responsive layout check + zero console/page/external errors
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});

# ADR-262: Upgrade Pinned `signal-desk-ui` Source Snapshot (`e9efdd91` → `86c6dbc7`) & Build `SignalDeskBoards`

- **Status:** Accepted
- **Date:** 2026-12-07
- **Deciders:** Console & Governance Engineering
- **Supersedes / Extends:** ADR-261 (Signal-Desk Console v2 Shell)

## Context
`apps/web` previously vendored only the minimal `Button` subset of `mehtama1234/signal-desk-ui` at commit `e9efdd910b43892e5b322fa6f2ff95ce92af3daa`. As a result, operator governance surfaces (`TrustStatusBar`, consent ledgers, scoped agent approval diffs, and concurrent edit conflict resolution) either relied on ad-hoc inline HTML/CSS or lacked dedicated interactive boards.

Upstream `mehtama1234/signal-desk-ui` at commit `86c6dbc7d61cbd35a5ffb1551f329d1df1dfe05d` (`86c6dbc7`) provides zero-external-dependency (`react` / `react-dom` only) editorial and governance primitives:
- Core primitives: `Button`, `StatusTag`, `GapMark`, `Cards`, `Overlays` (`Dialog`, `Disclosure`), `IconButton`, `Forms`
- Admin governance: `ConsentLedgerTable` with dual-encoded states, masked cryptographic signatures, and safe-first revoke confirmation dialog
- Agent review: `ApprovalReview` with word-level diff, `willChange` / `wontChange` boundary lists, change map, and decline reasons
- Conflict resolution: `ConflictPicker` for side-by-side concurrent edit resolution

## Decision
1. **Upgrade the pinned source snapshot** in `apps/web/src/signal-desk-ui/src/` from `e9efdd91` to `86c6dbc7` (42 vendored files, zero external dependencies beyond `react` and `react-dom`), documenting exact provenance and minimal React 19 / subset adaptations in `apps/web/src/signal-desk-ui/README.md`.
2. **Create `apps/web/src/SignalDeskBoards.tsx`** mounted lazily inside ScottyStudio under `<PanelBoundary>` + `<Suspense>`, combining:
   - Explicit honesty banner (`Signal Desk UI (86c6dbc7) Operator Boards — Repository / Synthetic Preview; hosted routes remain fail-closed (503) and external M4/M5 gates remain open.`)
   - Real `StatusTag` posture badges (`M4/M5: External Gates Open`, `Hosted Gate: 69/101 held · fail-closed`)
   - `ConsentLedgerTable` backed by `api("consents/grants")` with a clean synthetic preview fallback when unpopulated
   - `ApprovalReview` for a scoped VaultOps refund policy change diff with explicit `willChange` / `wontChange` boundaries
   - `ConflictPicker` for side-by-side resolution of a concurrent reviewer vs. support-agent refund disposition conflict
3. **Upgrade `apps/web/src/TrustStatusBar.tsx`** to render real vendored `StatusTag` and `Button` components while preserving all existing accessibility landmarks, text assertions, and responsive behavior.
4. **Verify with Playwright E2E** (`apps/web/e2e/signal_desk_boards.spec.ts` and `apps/web/e2e/console_v2.spec.ts`) across desktop/mobile light and dark themes with zero console/page/external errors and zero horizontal overflow.

## Consequences
- **Positive:** Operator governance, approval, and conflict-resolution UIs share the exact Signal Desk design tokens, accessibility semantics, and dual-encoded status language without adding any third-party npm packages or hosted runtime coupling.
- **Honesty boundary:** Synthetic preview data is explicitly labeled via `StatusTag kind="illustrative"` and the honesty banner; hosted routes remain fail-closed (503) and external M4/M5 gates remain open.
- **Maintenance:** Future upgrades from `signal-desk-ui` refresh the exact 42-file manifest recorded in `apps/web/src/signal-desk-ui/README.md`.

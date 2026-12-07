# ADR-261: Signal-Desk Console v2 — Code-Split Bundles, Trust Status Bar, Command Palette, and Resilience Primitives

- Status: Accepted
- Date: 2026-12-07

## Context

`apps/web/src/main.tsx` currently imports the public landing page, governance
controls, platform operations console, and all product workspace panels eagerly
into a single monolithic client bundle. As the Signal-Desk Console expanded to
host four product workspaces (`ForgeProof`, `VaultOps`, `CiteDesk`,
`ScottyStudio`), executive decision replay (ADR-259), and GEPA Pareto evolution
(ADR-260), operators encountered three ergonomic and resilience gaps:

1. **Bundle bloat across routes:** Visitors loading the public landing page or
   switching to `/workspace/governance` or `/workspace/operations` download
   unrelated workspace code up front.
2. **Ambient trust visibility and navigation latency:** Operators had to inspect
   multiple panels to confirm active tenant identity, role, hosted fail-closed
   gate posture (`69/101 held · fail-closed`), M4/M5 acceptance status, and
   kill-switch state, and lacked keyboard-first navigation across workspaces
   and control views.
3. **Panel failure blast radius and telemetry readability:** An unhandled render
   error in one panel could blank the entire console, hosted `503` holds lacked
   a dedicated fail-closed notice component, and reliability metrics lacked
   lightweight visual gauges free of third-party charting dependencies.

## Decision

1. **Route-Level Code-Splitting (`React.lazy` + `Suspense`):**
   - Split the top-level route entry points into lazy-loaded bundles for the
     landing (`/`), governance (`/workspace/governance`), operations
     (`/workspace/operations`), and workspace (`/workspace`) views using
     `React.lazy` wrapped in an accessible `Suspense` fallback.
   - Keep initial route hydration lightweight without changing backend API
     contracts or route authorization checks.

2. **Persistent `TrustStatusBar`:**
   - Render a persistent status landmark
     (`section[aria-label="Global Trust and Governance Status"]`) across
     authenticated console views.
   - Surface the active tenant identifier, operator role, hosted route-matrix
     posture (`69/101 held · fail-closed`), external M4/M5 acceptance status
     (`not_established`), and live kill-switch posture at a glance.

3. **Keyboard-First `⌘K` `CommandPalette`:**
   - Provide a `CommandPalette` dialog (`aria-label="Command Palette"`) that
     opens via global keyboard shortcuts (`Ctrl+K` / `Meta+K`) or an explicit
     header trigger button (`aria-label="Open command palette"`).
   - Support live command filtering (`aria-label="Filter commands"`), keyboard
     `ArrowUp`/`ArrowDown` selection, `Enter` execution for workspace and route
     switching (including jumping directly to `ScottyStudio` and other product
     workspaces), and `Escape` dismissal.

4. **Per-Panel Error Isolation, Hosted `503` UX, and Inline SVG Gauges:**
   - **`PanelBoundary`:** Wrap individual workspace and governance panels in a
     React error boundary so a runtime fault in one panel degrades locally with
     a recovery affordance instead of unmounting the surrounding shell.
   - **`HostedGateNotice`:** Provide a structured fail-closed notice component
     for `503` hosted route holds so operators see why a gated endpoint is
     withheld rather than a generic network error.
   - **`ReliabilityGauges`:** Render zero-dependency inline `<svg>` reliability
     and telemetry gauges inside
     `section[aria-label="Reliability and Telemetry Gauges"]` (surfaced in
     `ScottyStudio`), paired with an explicit `not_established` honesty caption
     preserving ADR-238 repository-local evidence boundaries.

## Non-Goals and Scope Boundaries

- **UI ergonomics and resilience only:** Console v2 improves bundle loading,
  ambient governance visibility, keyboard navigation, and client-side fault
  containment.
- **No relaxation of hosted or field gates:** Hosted route holds (`503`,
  `69/101 held · fail-closed`), ADR-012 tenant isolation, `Cache-Control:
  no-store` requirements, and external M4/M5 field acceptance gates
  (`external_m5_acceptance = "not_established"`,
  `hosted_release_authorized = False`,
  `evidence_class = "repository_local_only"`) remain strictly unchanged.
- **Zero external runtime assets:** All icons and `ReliabilityGauges` render as
  inline SVG with no third-party CDN requests or charting library dependencies.

## Consequences

- Public landing, governance, operations, and workspace routes load smaller,
  independently chunked bundles via `React.lazy` and `Suspense`.
- Operators have continuous visibility into tenant, role, fail-closed hosted
  gate posture, M4/M5 status, and kill-switch state, plus keyboard-first `⌘K`
  navigation across workspaces.
- End-to-end Playwright coverage in `apps/web/e2e/console_v2.spec.ts` verifies
  the `TrustStatusBar`, `CommandPalette` (button trigger, filtering, `Enter`
  navigation to `ScottyStudio`, `Control+k` re-open, and `Escape` close),
  inline SVG `ReliabilityGauges` with the `not_established` honesty caption,
  zero horizontal overflow, and zero console, page, or external network errors
  across desktop and mobile light/dark projects.

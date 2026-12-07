# ADR-259: Executive Decision Replay & Governance Command Center UI Component

- Status: Accepted
- Date: 2026-12-07

## Context

Executive reviewers and governance operators need a single, read-only surface to
inspect how a decision moved across the platform's four planes: source
provenance (CiteDesk), policy cap and authority gating (Plane 1), contextual
privacy egress enforcement (ADR-249/252), deterministic verification and
idempotent write recovery (ForgeProof / VaultOps), and human approval coupled
with OpenTelemetry and TITO KV-cache telemetry (ADR-256).

At the same time, hosted production routes remain fail-closed (`503`) and
external M4/M5 field evidence is not yet established. Any governance UI preview
must state that boundary explicitly and avoid implying live production claims or
altering existing navigation and end-to-end test contracts before a controlled
mount.

## Decision

Introduce a standalone, read-only React 19 + TypeScript strict-mode component at
`apps/web/src/DecisionReplay.tsx` exporting
`DecisionReplay({ tenant = "demo" }: { tenant?: string })`:

1. **Explicit Honesty Banner:** Renders a prominent `role="status"` callout at
   the top of the view stating:
   `"Repository / Synthetic Preview — Hosted routes remain fail-closed (503); external M4/M5 field evidence not established."`
2. **North Star KPI Strip:** Displays four tenant-scoped summary indicators:
   - Verified Resolutions / Paid Operator Hour (explicitly labeled
     `synthetic preview`),
   - Unauthorized Actions (`0`),
   - Active Tenant (`tenant`),
   - Privacy Egress Status (`digest-only · 0 raw secret leaks`).
3. **Interactive 5-Link Cryptographic Decision Chain Inspector:** Allows clicking
   any of the five hash-linked stages to inspect its plane, ADR reference,
   UTC timestamp, evidence span, SHA-256 digest, and parent SHA-256 link:
   1. `Source Span (CiteDesk)`
   2. `Policy Cap & Authority (Plane 1)`
   3. `Privacy Egress Audit (ADR-249/252)`
   4. `Verifier Proof Bundle (ForgeProof / VaultOps)`
   5. `Human Approval & OTel Trace (ADR-256)`
4. **OpenTelemetry Span Latency & KV-Cache Flamegraph Table:** Renders a compact
   Plane 1–4 span timeline bar table showing per-span offset, duration in
   milliseconds, KV-cache hit ratio, and gate status using Signal Desk CSS
   classes and light/dark theme tokens (`--bg`, `--paper`, `--tint`, `--line`,
   `--text`, `--sub`, `--accent`, `--cat-1..3`).
5. **Unmounted Isolation:** Do not modify `apps/web/src/main.tsx` or any
   existing frontend or backend files in this change so all existing Playwright
   E2E tests remain untouched while the component is compiled and typechecked
   for clean future mounting.

## Consequences

- `apps/web/src/DecisionReplay.tsx` is verified by `tsc --noEmit` and
  `vite build` without perturbing existing routes, navigation, or E2E suites.
- The component is strictly read-only, uses no unguarded network mutations, and
  inherits Signal Desk light/dark/high-contrast theme tokens automatically.
- Mounting the view into `main.tsx` and wiring live tenant-scoped replay
  endpoints remains a separate, explicitly gated follow-up once hosted M4/M5
  evidence and backend contracts are established.

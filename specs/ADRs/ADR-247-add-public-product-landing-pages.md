# ADR-247: Add public product landing pages

- Status: Accepted
- Date: 2026-12-07

## Context

The same-origin Signal Desk console already provides authenticated workspaces
for ForgeProof, VaultOps, CiteDesk, and ScottyStudio. It lacked a public entry
page and product-specific routes, so first-time visitors had no clear way to
understand the platform or reach a product workspace.

## Decision

Add a public Agent OS home page at `/` and product pages at
`/products/{forgeproof,vaultops,citedesk,scottystudio}` using the pinned Signal
Desk tokens and button component. Keep the authenticated, backend-connected
console at `/workspace`; product calls to action deep-link to the chosen
workspace. The static server falls back to the SPA entry point for browser
routes but leaves unknown `/v1` paths as API errors.

Landing copy describes implemented local capabilities without claiming hosted
qualification, customer deployment, provider deletion, or external M5
acceptance. Tenant authorization, review checkpoints, and evidence gates stay
in the application and backend.

## Consequences

The landing pages make the existing product surfaces discoverable while
preserving the `/v1` API contract. Tests cover the public-to-product-to-workspace
journey and the established workspace end-to-end flows. Browser deep links
work in Vite, the test server, and the production container.

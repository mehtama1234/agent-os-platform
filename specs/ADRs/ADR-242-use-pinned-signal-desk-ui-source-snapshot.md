# ADR-242: Use a pinned Signal Desk UI source snapshot

- Status: Accepted
- Date: 2026-12-06

## Context

The Agent OS console needs to share the Signal Desk component language while
remaining part of the backend's same-origin Docker build. The UI kit's package is
hosted in a private registry that the current build identity cannot read. A
private Git package dependency would also make CI and container builds depend
on credentials for a second repository.

## Decision

The React console vendors only the Signal Desk design tokens, base styles, and
primary button source needed by its existing screens. The snapshot records the
upstream commit `e9efdd910b43892e5b322fa6f2ff95ce92af3daa` and preserves source
paths. The console continues to call `/v1` on the same origin; Vite proxies that
path in development, and the backend container serves the production build.

## Consequences

Frontend builds remain self-contained and need no runtime access to the private
UI repository. Updating the kit requires an intentional snapshot refresh and
verification against the recorded upstream version. The UI pages continue to
use existing backend API operations and hosted fail-closed gates.

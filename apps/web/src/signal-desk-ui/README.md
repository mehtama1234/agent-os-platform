# Signal Desk UI source snapshot

The web console uses Signal Desk design tokens, base styles, core UI
primitives, and operator governance/agent/conflict board components. These
files are vendored from `mehtama1234/signal-desk-ui` at commit
`86c6dbc7d61cbd35a5ffb1551f329d1df1dfe05d` (`86c6dbc7`, upgraded from
`e9efdd910b43892e5b322fa6f2ff95ce92af3daa` under ADR-262).

The snapshot is deliberately scoped to zero-external-dependency (`react` /
`react-dom` only) core, admin, agent, and conflict-board components plus their
exact local transitive imports so `apps/web` compiles cleanly with
`tsc --noEmit && vite build`.

## Minimal local adaptations for React 19 & subset bundling
- `src/components/place.ts`: `useEdgeSlide` accepts `RefObject<HTMLElement | null>` for React 19 `@types/react`.
- `src/components/Forms.tsx`: `RadioGroup` narrows `Boolean(error)` before passing to `cx(...)` for React 19 `ReactNode` (`bigint`) strictness.
- `src/content/words.ts`: trimmed unvendored area re-exports (`words-areas`, `shortcuts-words`, `inline-words`, `pages-words`, etc.) while preserving all core word exports and re-exports for the vendored modules below.

## Vendored files (42)
- `src/tokens.css`
- `src/base.css`
- `src/icons.tsx`
- `src/utils.ts`
- `src/css.d.ts`
- `src/charts/format.ts`
- `src/components/Button.tsx`
- `src/components/Button.css`
- `src/components/Status.tsx`
- `src/components/Status.css`
- `src/components/Cards.tsx`
- `src/components/Cards.css`
- `src/components/Forms.tsx`
- `src/components/Forms.css`
- `src/components/Overlays.tsx`
- `src/components/Overlays.css`
- `src/components/IconButton.tsx`
- `src/components/IconButton.css`
- `src/components/place.ts`
- `src/admin/ConsentLedgerTable.tsx`
- `src/admin/consent-ledger.css`
- `src/admin/parts.tsx`
- `src/admin/admin.css`
- `src/admin/guardrail.css`
- `src/agent/Approve.tsx`
- `src/agent/approve.css`
- `src/agent/Agent.tsx`
- `src/agent/agent.css`
- `src/apps/ConflictBoard.tsx`
- `src/apps/conflictboard.css`
- `src/pictures/common.tsx`
- `src/shared/diff.ts`
- `src/shared/field.tsx`
- `src/content/words.ts`
- `src/content/admin-words.ts`
- `src/content/agent-words.ts`
- `src/content/display-words.ts`
- `src/content/errors-board-words.ts`
- `src/content/figure-words.ts`
- `src/content/foundations-words.ts`
- `src/content/layout-words.ts`
- `src/content/share-words.ts`

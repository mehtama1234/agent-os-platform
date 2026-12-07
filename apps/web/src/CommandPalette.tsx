import { useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties, KeyboardEvent } from "react";

export interface PaletteAction {
  id: string;
  label: string;
  group: string;
  keywords?: string;
  run: () => void;
}

export interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  actions: PaletteAction[];
}

const backdropStyle: CSSProperties = {
  position: "fixed",
  inset: 0,
  zIndex: 1000,
  display: "flex",
  alignItems: "flex-start",
  justifyContent: "center",
  padding: "min(12vh, 5rem) 1rem 1rem",
  background: "rgba(15, 23, 42, 0.48)",
  boxSizing: "border-box",
};

const panelStyle: CSSProperties = {
  width: "100%",
  maxWidth: "560px",
  maxHeight: "min(75vh, 540px)",
  display: "flex",
  flexDirection: "column",
  background: "var(--paper)",
  color: "var(--text)",
  border: "1px solid var(--line)",
  borderRadius: "10px",
  boxShadow: "0 18px 48px rgba(0, 0, 0, 0.24)",
  overflow: "hidden",
  boxSizing: "border-box",
};

const searchRowStyle: CSSProperties = {
  display: "flex",
  alignItems: "center",
  gap: "0.5rem",
  padding: "0.75rem 0.9rem",
  borderBottom: "1px solid var(--line)",
  background: "var(--tint)",
};

const inputStyle: CSSProperties = {
  flex: 1,
  minWidth: 0,
  border: "none",
  outline: "none",
  background: "transparent",
  color: "var(--text)",
  fontSize: "0.95rem",
  lineHeight: 1.4,
};

const listStyle: CSSProperties = {
  overflowY: "auto",
  padding: "0.4rem",
  margin: 0,
  listStyle: "none",
  display: "flex",
  flexDirection: "column",
  gap: "0.2rem",
};

const footerStyle: CSSProperties = {
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  justifyContent: "space-between",
  gap: "0.4rem 0.75rem",
  padding: "0.5rem 0.9rem",
  borderTop: "1px solid var(--line)",
  background: "var(--tint)",
  color: "var(--sub)",
  fontSize: "0.74rem",
};

export function CommandPalette({
  open,
  onClose,
  actions,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const filteredActions = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return actions;
    return actions.filter((action) => {
      const haystack = `${action.label} ${action.group} ${action.keywords ?? ""}`.toLowerCase();
      return haystack.includes(normalized);
    });
  }, [actions, query]);

  useEffect(() => {
    if (!open) return;
    setQuery("");
    setSelectedIndex(0);
    const frame = requestAnimationFrame(() => {
      inputRef.current?.focus();
    });
    return () => cancelAnimationFrame(frame);
  }, [open]);

  useEffect(() => {
    if (selectedIndex >= filteredActions.length) {
      setSelectedIndex(filteredActions.length > 0 ? filteredActions.length - 1 : 0);
    }
  }, [filteredActions.length, selectedIndex]);

  useEffect(() => {
    if (!open) return;
    function handleWindowKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    }
    window.addEventListener("keydown", handleWindowKeyDown);
    return () => window.removeEventListener("keydown", handleWindowKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  function executeAction(action: PaletteAction) {
    onClose();
    action.run();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (filteredActions.length > 0) {
        setSelectedIndex((current) => (current + 1) % filteredActions.length);
      }
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (filteredActions.length > 0) {
        setSelectedIndex(
          (current) => (current - 1 + filteredActions.length) % filteredActions.length,
        );
      }
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      const target = filteredActions[selectedIndex];
      if (target) {
        executeAction(target);
      }
    }
  }

  return (
    <div
      style={backdropStyle}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Command Palette"
        style={panelStyle}
        onKeyDown={handleKeyDown}
      >
        <div style={searchRowStyle}>
          <input
            ref={inputRef}
            type="search"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setSelectedIndex(0);
            }}
            placeholder="Jump to workspace, replay, or governance…"
            aria-label="Filter commands"
            style={inputStyle}
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close command palette"
            style={{
              padding: "0.2rem 0.5rem",
              borderRadius: "6px",
              border: "1px solid var(--line)",
              background: "var(--paper)",
              color: "var(--sub)",
              fontSize: "0.75rem",
              flexShrink: 0,
            }}
          >
            Esc
          </button>
        </div>

        <ul role="listbox" aria-label="Available commands" style={listStyle}>
          {filteredActions.length === 0 ? (
            <li
              style={{
                padding: "1rem 0.75rem",
                color: "var(--sub)",
                fontSize: "0.86rem",
                textAlign: "center",
              }}
            >
              No matching commands.
            </li>
          ) : (
            filteredActions.map((action, index) => {
              const selected = index === selectedIndex;
              return (
                <li key={action.id} role="option" aria-selected={selected}>
                  <button
                    type="button"
                    onMouseEnter={() => setSelectedIndex(index)}
                    onClick={() => executeAction(action)}
                    style={{
                      width: "100%",
                      display: "flex",
                      flexWrap: "wrap",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: "0.4rem 0.75rem",
                      textAlign: "left",
                      padding: "0.6rem 0.75rem",
                      borderRadius: "7px",
                      border: selected
                        ? "1px solid var(--accent)"
                        : "1px solid transparent",
                      background: selected ? "var(--tint)" : "transparent",
                      color: "var(--text)",
                      boxSizing: "border-box",
                    }}
                  >
                    <span
                      style={{
                        fontWeight: selected ? 600 : 500,
                        minWidth: 0,
                        overflowWrap: "anywhere",
                      }}
                    >
                      {action.label}
                    </span>
                    <span
                      style={{
                        fontSize: "0.74rem",
                        color: "var(--sub)",
                        padding: "0.12rem 0.45rem",
                        borderRadius: "999px",
                        border: "1px solid var(--line)",
                        background: "var(--paper)",
                        flexShrink: 0,
                      }}
                    >
                      {action.group}
                    </span>
                  </button>
                </li>
              );
            })
          )}
        </ul>

        <div style={footerStyle}>
          <span>↑↓ Navigate · ↵ Run · Esc Close</span>
          <span>
            {filteredActions.length} of {actions.length} commands
          </span>
        </div>
      </div>
    </div>
  );
}

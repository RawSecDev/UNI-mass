"use client";

import { useEffect, useState } from "react";

const KEY = "unimass_theme";

export function applyTheme(theme: string) {
  const resolved =
    theme === "system"
      ? window.matchMedia("(prefers-color-scheme: light)").matches
        ? "light"
        : "dark"
      : theme;
  document.documentElement.dataset.umTheme = resolved;
  localStorage.setItem(KEY, theme);
}

export function ThemeScript() {
  // runs before hydration to avoid flash — dark is the UNI-MASS default
  const code = `(function(){try{var t=localStorage.getItem("${KEY}")||"dark";var r=t==="system"?(matchMedia("(prefers-color-scheme: light)").matches?"light":"dark"):t;document.documentElement.dataset.umTheme=r;}catch(e){document.documentElement.dataset.umTheme="dark";}})();`;
  return <script dangerouslySetInnerHTML={{ __html: code }} />;
}

const OPTIONS = [
  { key: "dark", label: "Dark", color: "#0090ff" },
  { key: "light", label: "Light", color: "#006efe" },
  { key: "midnight", label: "Midnight", color: "#22d3ee" },
  { key: "emerald", label: "Emerald", color: "#34d399" },
  { key: "violet", label: "Violet", color: "#a78bfa" },
  { key: "sunset", label: "Sunset", color: "#fb923c" },
  { key: "system", label: "Auto", color: "#888888" },
];

export function ThemeSwitch() {
  const [theme, setTheme] = useState("dark");
  const [open, setOpen] = useState(false);
  useEffect(() => {
    setTheme(localStorage.getItem(KEY) || "dark");
  }, []);
  const current = OPTIONS.find((o) => o.key === theme) ?? OPTIONS[0];
  return (
    <span data-um-theme-slot style={{ position: "relative" }}>
      <button type="button" className="um-userchip" aria-label="Theme" title={`Theme: ${current.label}`}
        onClick={() => setOpen((o) => !o)}
        style={{ display: "inline-flex", alignItems: "center", gap: 7 }}>
        <span style={{ width: 12, height: 12, borderRadius: "50%", background: current.color, boxShadow: `0 0 8px ${current.color}` }} />
      </button>
      {open && (
        <span className="um-panel" style={{
          position: "absolute", right: 0, top: "calc(100% + 8px)", zIndex: 70, display: "block",
          padding: 6, borderRadius: 10, background: "var(--um-background-200)", border: "1px solid var(--um-border)", minWidth: 150,
        }}>
          {OPTIONS.map((o) => (
            <button key={o.key} type="button"
              onClick={() => { setTheme(o.key); applyTheme(o.key); setOpen(false); }}
              style={{
                display: "flex", alignItems: "center", gap: 9, width: "100%", padding: "7px 10px",
                background: theme === o.key ? "var(--um-gray-200)" : "transparent", border: 0, borderRadius: 7,
                color: "var(--um-text)", cursor: "pointer", fontSize: 13, textAlign: "left",
              }}>
              <span style={{ width: 11, height: 11, borderRadius: "50%", background: o.color, boxShadow: `0 0 6px ${o.color}` }} />
              {o.label}
            </button>
          ))}
        </span>
      )}
    </span>
  );
}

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
  document.documentElement.dataset.uafTheme = resolved;
  localStorage.setItem(KEY, theme);
}

export function ThemeScript() {
  // runs before hydration to avoid flash — dark is the uaf_suite default
  const code = `(function(){try{var t=localStorage.getItem("${KEY}")||"dark";var r=t==="system"?(matchMedia("(prefers-color-scheme: light)").matches?"light":"dark"):t;document.documentElement.dataset.uafTheme=r;}catch(e){document.documentElement.dataset.uafTheme="dark";}})();`;
  return <script dangerouslySetInnerHTML={{ __html: code }} />;
}

const OPTIONS = [
  { key: "light", label: "Light", icon: <circle cx="7" cy="7" r="3.5" /> },
  { key: "dark", label: "Dark", icon: <path d="M11.5 1.5a6 6 0 1 0 0 11 4.7 4.7 0 0 1 0-11Z" /> },
  { key: "system", label: "Auto", icon: <rect x="1.5" y="2.5" width="11" height="9" rx="1.5" /> },
];

export function ThemeSwitch() {
  const [theme, setTheme] = useState("dark");
  useEffect(() => {
    setTheme(localStorage.getItem(KEY) || "dark");
  }, []);
  return (
    <span data-uaf-theme-slot>
      <span className="uaf-theme-switch" role="group" aria-label="Theme">
        {OPTIONS.map((o) => (
          <button
            key={o.key}
            type="button"
            className="uaf-theme-option"
            aria-pressed={theme === o.key}
            title={o.label}
            onClick={() => {
              setTheme(o.key);
              applyTheme(o.key);
            }}
          >
            <svg viewBox="0 0 14 14">{o.icon}</svg>
          </button>
        ))}
      </span>
    </span>
  );
}

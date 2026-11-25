"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const ITEMS = [
  { href: "/", label: "Dashboard", icon: "◆" },
  { href: "/pending", label: "My Pending", icon: "◈" },
  { href: "/workspace", label: "Workspace", icon: "▦" },
  { href: "/reports", label: "My Report", icon: "▥" },
  { href: "/sar", label: "SAR Proforma", icon: "▤" },
  { href: "/attendance", label: "Presence", icon: "◷" },
  { href: "/oric", label: "ORIC Records", icon: "◉" },
  { href: "/profile", label: "My Profile", icon: "◍" },
  { href: "/admin", label: "Admin", icon: "⚙" },
];

const HIDE_ON = ["/login", "/claim"];

export function Sidenav() {
  const pathname = usePathname();
  const [open, setOpen] = useState(true);
  const [ready, setReady] = useState(false);
  const hide = HIDE_ON.some((p) => pathname.startsWith(p));

  useEffect(() => {
    const saved = localStorage.getItem("unimass_sidebar");
    setOpen(saved == null ? true : saved === "1");
    setReady(true);
  }, []);

  useEffect(() => {
    if (!ready) return;
    const w = hide ? "0px" : open ? "224px" : "66px";
    document.documentElement.style.setProperty("--sidenav-w", w);
    localStorage.setItem("unimass_sidebar", open ? "1" : "0");
  }, [open, hide, ready]);

  useEffect(() => () => {
    document.documentElement.style.setProperty("--sidenav-w", "0px");
  }, []);

  if (hide) return null;

  return (
    <aside className={`uaf-sidenav${open ? " open" : ""}`} aria-label="Main menu">
      <Link className="uaf-sidenav-brand" href="/">
        <span className="uaf-logo-badge" aria-hidden="true">U</span>
        <span className="uaf-sidenav-lbl uaf-sidenav-brand-name">
          UNI<span className="uaf-logo-mass">·MASS</span>
        </span>
      </Link>
      <nav className="uaf-sidenav-menu">
        {ITEMS.map((it) => {
          const active = it.href === "/" ? pathname === "/" : pathname.startsWith(it.href);
          return (
            <Link key={it.href} href={it.href}
              className={active ? "uaf-active" : undefined}
              title={open ? undefined : it.label}>
              <span className="uaf-sidenav-ico" aria-hidden="true">{it.icon}</span>
              <span className="uaf-sidenav-lbl">{it.label}</span>
            </Link>
          );
        })}
      </nav>
      <button type="button" className="uaf-sidenav-fold"
        onClick={() => setOpen((o) => !o)}
        aria-label={open ? "Collapse sidebar" : "Expand sidebar"}
        title={open ? "Collapse" : "Expand"}>
        <span className="uaf-sidenav-chev">❯</span>
      </button>
    </aside>
  );
}

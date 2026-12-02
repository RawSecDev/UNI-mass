"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import { canSeeNav } from "./topbar";

const ITEMS = [
  { href: "/", label: "Dashboard", icon: "◆" },
  { href: "/events", label: "Events", icon: "▣" },
  { href: "/pending", label: "My Pending", icon: "◈" },
  { href: "/directory", label: "Directory", icon: "☰", roles: ["HOD", "DEAN", "VC", "ORIC", "REGISTRAR", "ADMIN"] },
  { href: "/workspace", label: "Workspace", icon: "▦" },
  { href: "/reports", label: "My Report", icon: "▥" },
  { href: "/sar", label: "SAR Proforma", icon: "▤" },
  { href: "/attendance", label: "Presence", icon: "◷" },
  { href: "/oric", label: "ORIC Records", icon: "◉", roles: ["ORIC", "VC", "REGISTRAR", "ADMIN"] },
  { href: "/profile", label: "My Profile", icon: "◍" },
  { href: "/admin", label: "Admin", icon: "⚙", roles: ["ADMIN", "REGISTRAR"] },
  // Django admin proxied in-domain — plain <a>, not a Next route.
  { href: "/sysadmin/", label: "API Admin", icon: "☁", roles: ["ADMIN", "REGISTRAR"], raw: true },
];

const HIDE_ON = ["/login", "/claim"];

export function Sidenav() {
  const pathname = usePathname();
  const [open, setOpen] = useState(true);
  const [ready, setReady] = useState(false);
  const [user, setUser] = useState<any>(null);
  const hide = HIDE_ON.some((p) => pathname.startsWith(p));

  useEffect(() => { api<any>("/v1/accounts/me").then(setUser).catch(() => {}); }, []);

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
        <span className="uaf-brand-mark" aria-hidden="true" />
        <span className="uaf-sidenav-lbl uaf-sidenav-brand-name">UNI-mass</span>
      </Link>
      <nav className="uaf-sidenav-menu">
        {ITEMS.filter((it) => canSeeNav(it, user)).map((it) => {
          const active = it.href === "/" ? pathname === "/" : pathname.startsWith(it.href);
          const cls = active ? "uaf-active" : undefined;
          const body = (
            <>
              <span className="uaf-sidenav-ico" aria-hidden="true">{it.icon}</span>
              <span className="uaf-sidenav-lbl">{it.label}</span>
            </>
          );
          return (it as { raw?: boolean }).raw ? (
            <a key={it.href} href={it.href} className={cls} title={open ? undefined : it.label}>{body}</a>
          ) : (
            <Link key={it.href} href={it.href} className={cls}
              title={open ? undefined : it.label}>{body}</Link>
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

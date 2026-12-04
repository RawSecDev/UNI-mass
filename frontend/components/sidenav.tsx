"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import { canSeeNav } from "./topbar";

// Datapool-first product (multi-reports.md §6.2): SAR is a generated output,
// not a faculty-facing surface. Flip env to re-enable when report generation ships.
const SAR_ENABLED = process.env.NEXT_PUBLIC_ENABLE_SAR === "1";

const ITEMS = [
  { href: "/", label: "Dashboard", icon: "◆" },
  { href: "/events", label: "Events", icon: "▣" },
  { href: "/pending", label: "My Pending", icon: "◈" },
  { href: "/directory", label: "Directory", icon: "☰", roles: ["HOD", "DEAN", "VC", "ORIC", "REGISTRAR", "ADMIN"] },
  { href: "/workspace", label: "Workspace", icon: "▦" },
  { href: "/reports", label: "My Report", icon: "▥" },
  ...(SAR_ENABLED ? [{ href: "/sar", label: "SAR Proforma", icon: "▤" }] : []),
  { href: "/attendance", label: "Presence", icon: "◷" },
  { href: "/oric", label: "ORIC Records", icon: "◉", roles: ["ORIC", "VC", "REGISTRAR", "ADMIN"] },
  { href: "/profile", label: "My Profile", icon: "◍" },
  { href: "/admin", label: "Admin", icon: "⚙", roles: ["ADMIN", "REGISTRAR"] },
  { href: "/admin/workflows", label: "Chains", icon: "⛓", roles: ["ADMIN", "REGISTRAR"] },
  { href: "/platform", label: "Platform", icon: "◆", roles: ["PLATFORM_ADMIN"] },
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
    <aside className={`um-sidenav${open ? " open" : ""}`} aria-label="Main menu">
      <Link className="um-sidenav-brand" href="/">
        <span className="um-brand-mark" aria-hidden="true" />
        <span className="um-sidenav-lbl um-sidenav-brand-name">UNI-mass</span>
      </Link>
      <nav className="um-sidenav-menu">
        {ITEMS.filter((it) => {
          const rs = (user?.roles ?? []).map((r: any) => r.role ?? r);
          // the platform owner operates the console, not a university — hide tenant surfaces
          if (rs.includes("PLATFORM_ADMIN") && it.href !== "/platform" && it.href !== "/") return false;
          if (rs.includes("PLATFORM_ADMIN") && it.href === "/") return false; // / redirects to /platform for them
          return canSeeNav(it, user);
        }).map((it) => {
          const active = it.href === "/" ? pathname === "/" : pathname.startsWith(it.href);
          const cls = active ? "um-active" : undefined;
          const body = (
            <>
              <span className="um-sidenav-ico" aria-hidden="true">{it.icon}</span>
              <span className="um-sidenav-lbl">{it.label}</span>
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
      <button type="button" className="um-sidenav-fold"
        onClick={() => setOpen((o) => !o)}
        aria-label={open ? "Collapse sidebar" : "Expand sidebar"}
        title={open ? "Collapse" : "Expand"}>
        <span className="um-sidenav-chev">❯</span>
      </button>
    </aside>
  );
}

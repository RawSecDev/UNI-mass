"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { api, clearTokens } from "@/lib/api";
import { NotificationBell } from "./notification-bell";
import { ThemeSwitch } from "./theme";
import { canSeeNav } from "./topbar";

// Datapool-first product (multi-reports.md §6.2): SAR is a generated output,
// not a faculty-facing surface. Flip env to re-enable when report generation ships.
const SAR_ENABLED = process.env.NEXT_PUBLIC_ENABLE_SAR === "1";

const ITEMS = [
  { href: "/", label: "Dashboard", icon: "◆" },
  { href: "/events", label: "Data Pool", icon: "▣" },
  { href: "/pending", label: "My Pending", icon: "◈" },
  { href: "/directory", label: "Directory", icon: "☰", roles: ["HOD", "DEAN", "VC", "ORIC", "REGISTRAR", "ADMIN"] },
  { href: "/workspace", label: "Workspace", icon: "▦" },
  { href: "/reports", label: "My Report", icon: "▥" },
  ...(SAR_ENABLED ? [{ href: "/sar", label: "SAR Proforma", icon: "▤" }] : []),
  { href: "/attendance", label: "Presence", icon: "◷" },
  { href: "/oric", label: "ORIC Records", icon: "◉", roles: ["ORIC", "VC", "REGISTRAR", "ADMIN"] },
  { href: "/profile", label: "My Profile", icon: "◍" },
  { href: "/admin", label: "Admin", icon: "⚙", roles: ["ADMIN", "REGISTRAR"] },
  { href: "/admin/programs", label: "Academic", icon: "▧", roles: ["ADMIN", "REGISTRAR", "ORIC"] },
  { href: "/admin/workflows", label: "Chains", icon: "⛓", roles: ["ADMIN", "REGISTRAR"] },
  { href: "/user-guide", label: "User Guide", icon: "◈", roles: ["ADMIN"] },
];

const PORTAL_ITEMS = [
  { href: "/platform", label: "Overview", icon: "◆" },
  { href: "/user-guide", label: "User Guide", icon: "◈" },
  { href: "/platform/universities", label: "Universities", icon: "▤" },
  { href: "/platform/quotes", label: "Quotes", icon: "▥" },
  { href: "/platform/datapool", label: "Data Pool", icon: "◉" },
  { href: "/platform/reports", label: "Reports", icon: "▤" },
  { href: "/workspace", label: "Workspace", icon: "▦" },
  // Django admin proxied in-domain — plain <a>, not a Next route. Owner-only surface.
  { href: "/sysadmin/", label: "API Admin", icon: "☁", raw: true },
];

const HIDE_ON = ["/login", "/claim", "/landing"];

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
        {((user?.roles ?? []).map((r: any) => r.role ?? r).includes("PLATFORM_ADMIN")
          ? PORTAL_ITEMS
          : ITEMS.filter((it) => canSeeNav(it, user))
        ).map((it) => {
          const active = it.href === "/" || it.href === "/platform" ? pathname === it.href : pathname.startsWith(it.href);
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
      <div className="um-sidenav-bottom" aria-label="Account utilities">
        <div className="um-sidenav-quick">
          <Link className={`um-userchip um-sidenav-settings${pathname.startsWith("/settings") ? " um-active" : ""}`} href="/settings" title="Settings" aria-label="Settings">
            <span aria-hidden="true">⚙</span>
          </Link>
          <ThemeSwitch dropUp />
          <NotificationBell dropUp />
        </div>
        {user ? (
          <button
            type="button"
            className="um-userchip um-sidenav-user"
            title="Sign out"
            onClick={() => { clearTokens(); location.href = "/login"; }}
          >
            <span className="um-sidenav-ico" aria-hidden="true">◍</span>
            <span className="um-sidenav-lbl um-sidenav-user-label">{user.first_name || user.email}</span>
          </button>
        ) : (
          <Link className="um-userchip um-sidenav-user" href="/login">
            <span className="um-sidenav-ico" aria-hidden="true">◍</span>
            <span className="um-sidenav-lbl um-sidenav-user-label">Sign in</span>
          </Link>
        )}
      </div>
      <button type="button" className="um-sidenav-fold"
        onClick={() => setOpen((o) => !o)}
        aria-label={open ? "Collapse sidebar" : "Expand sidebar"}
        title={open ? "Collapse" : "Expand"}>
        <span className="um-sidenav-chev">❯</span>
      </button>
    </aside>
  );
}

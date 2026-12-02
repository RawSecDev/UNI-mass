"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { api, clearTokens } from "@/lib/api";
import { DutyClock } from "./dutyclock";
import { ThemeSwitch } from "./theme";

const NAV = [
  { href: "/", label: "Dashboard" },
  { href: "/events", label: "Events" },
  { href: "/pending", label: "My Pending" },
  { href: "/directory", label: "Directory", roles: ["HOD", "DEAN", "VC", "ORIC", "REGISTRAR", "ADMIN"] },
  { href: "/workspace", label: "Workspace" },
  { href: "/reports", label: "Reports" },
  { href: "/profile", label: "Profile" },
  { href: "/sar", label: "SAR" },
  { href: "/attendance", label: "Presence" },
  { href: "/oric", label: "ORIC", roles: ["ORIC", "VC", "REGISTRAR", "ADMIN"] },
  { href: "/admin", label: "Admin", roles: ["ADMIN", "REGISTRAR"] },
  // Django admin proxied in-domain — plain <a>, not a Next route.
  { href: "/sysadmin/", label: "API Admin", roles: ["ADMIN", "REGISTRAR"], raw: true },
];

export function roleCodes(user: any): string[] {
  return (user?.roles ?? []).map((r: any) => r?.role ?? r);
}

export function canSeeNav(item: { roles?: string[] }, user: any): boolean {
  if (!item.roles) return true;
  if (!user) return false;
  const rs = roleCodes(user);
  return item.roles.some((r) => rs.includes(r));
}

export function Topbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<any>(null);
  const [pending, setPending] = useState(0);
  const [unread, setUnread] = useState(0);
  const [notes, setNotes] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const bellRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api<any>("/v1/accounts/me").then(setUser).catch(() => {});
    api<any>("/v1/workflow/inbox?page_size=1").then((d) => setPending(d.count ?? 0)).catch(() => {});
    api<any>("/v1/notifications/unread").then((d) => setUnread(d.count ?? 0)).catch(() => {});
  }, []);

  useEffect(() => {
    function onClick(e: MouseEvent) {
      if (bellRef.current && !bellRef.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, []);

  async function toggleBell() {
    if (!open) {
      const d = await api<any>("/v1/notifications?page_size=15").catch(() => null);
      if (d) setNotes(d.results ?? []);
    }
    setOpen(!open);
  }

  async function openNote(n: any) {
    if (!n.read_at) {
      await api(`/v1/notifications/${n.id}/read`, { method: "POST" }).catch(() => {});
      setUnread((u) => Math.max(0, u - 1));
    }
    setOpen(false);
    if (n.link) router.push(n.link);
  }

  return (
    <nav className="uaf-topbar" aria-label="Portal navigation">
      <div className="uaf-nav">
        {NAV.filter((n) => canSeeNav(n, user)).map((n) =>
          (n as { raw?: boolean }).raw ? (
            <a key={n.href} href={n.href}>{n.label}</a>
          ) : (
            <Link
              key={n.href}
              href={n.href}
              className={pathname === n.href ? "uaf-active" : undefined}
            >
              {n.label}
              {n.href === "/pending" && pending > 0 && (
                <span className="uaf-badge" style={{ marginLeft: 6 }}>{pending}</span>
              )}
            </Link>
          ),
        )}
      </div>
      <DutyClock />
      <ThemeSwitch />
      <div ref={bellRef} style={{ position: "relative" }}>
        <button
          type="button" className="uaf-userchip" onClick={toggleBell}
          title="Notifications" aria-label="Notifications"
        >
          ◈{unread > 0 && <span className="uaf-badge" style={{ marginLeft: 5 }}>{unread}</span>}
        </button>
        {open && (
          <div className="uaf-panel" style={{
            position: "absolute", right: 0, top: "calc(100% + 8px)", width: 340, zIndex: 60,
            maxHeight: 420, overflowY: "auto",
          }}>
            <div className="uaf-panel-header">
              <h3 className="uaf-panel-title">Notifications</h3>
              <button className="uaf-button uaf-button-secondary uaf-btn--compact"
                onClick={async () => { await api("/v1/notifications/read_all", { method: "POST" }); setUnread(0); setNotes(notes.map((n) => ({ ...n, read_at: "now" }))); }}>
                Mark all read
              </button>
            </div>
            <div className="uaf-panel-body" style={{ padding: 0 }}>
              {notes.map((n) => (
                <button key={n.id} type="button" onClick={() => openNote(n)}
                  style={{
                    display: "block", width: "100%", textAlign: "left", border: 0, cursor: "pointer",
                    padding: "10px 14px", background: n.read_at ? "transparent" : "var(--uaf-accent-050)",
                    borderBottom: "1px solid var(--uaf-gray-200)",
                  }}>
                  <div style={{ fontWeight: n.read_at ? 450 : 650, fontSize: 13 }}>{n.title}</div>
                  {n.body && <div className="uaf-muted" style={{ fontSize: 12, marginTop: 2 }}>{n.body}</div>}
                  <div className="uaf-muted uaf-mono" style={{ fontSize: 11, marginTop: 4 }}>
                    {n.kind} · {n.created_at?.slice(0, 10)}
                  </div>
                </button>
              ))}
              {notes.length === 0 && (
                <div className="uaf-muted" style={{ padding: 18 }}>No notifications.</div>
              )}
            </div>
          </div>
        )}
      </div>
      {user ? (
        <button
          type="button" className="uaf-userchip" title="Sign out"
          onClick={() => { clearTokens(); location.href = "/login"; }}
        >
          {user.first_name || user.email}
        </button>
      ) : (
        <Link className="uaf-userchip" href="/login">Sign in</Link>
      )}
    </nav>
  );
}

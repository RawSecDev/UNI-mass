"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { api, clearTokens, hasOwnerBackup, restoreOwnerTokens } from "@/lib/api";
import { DutyClock } from "./dutyclock";
import { ThemeSwitch } from "./theme";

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
  const router = useRouter();
  const pathname = usePathname();
  // landing/login/claim render their own minimal chrome — no portal utilities
  if (pathname.startsWith("/login") || pathname.startsWith("/claim") || pathname.startsWith("/landing")) return null;
  const [user, setUser] = useState<any>(null);
  const [impersonating, setImpersonating] = useState(false);
  const [unread, setUnread] = useState(0);
  const [notes, setNotes] = useState<any[]>([]);
  const [open, setOpen] = useState(false);
  const bellRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setImpersonating(hasOwnerBackup());
    api<any>("/v1/accounts/me").then(setUser).catch(() => {});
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
    <>
    {impersonating && (
      <div style={{
        background: "var(--um-accent)", color: "white", padding: "7px 16px", display: "flex",
        justifyContent: "center", alignItems: "center", gap: 12, fontSize: 13, fontWeight: 650,
      }}>
        Support impersonation active — you are operating inside a tenant university.
        <button className="um-btn" style={{ padding: "3px 10px" }} onClick={() => {
          if (restoreOwnerTokens()) location.href = "/platform"; else clearTokens();
        }}>Return to owner console</button>
      </div>
    )}
    <nav className="um-topbar" aria-label="Portal utilities">
      <DutyClock />
      <ThemeSwitch />
      <div ref={bellRef} style={{ position: "relative" }}>
        <button
          type="button" className="um-userchip" onClick={toggleBell}
          title="Notifications" aria-label="Notifications"
        >
          ◈{unread > 0 && <span className="um-badge" style={{ marginLeft: 5 }}>{unread}</span>}
        </button>
        {open && (
          <div className="um-panel" style={{
            position: "absolute", right: 0, top: "calc(100% + 8px)", width: 340, zIndex: 60,
            maxHeight: 420, overflowY: "auto",
          }}>
            <div className="um-panel-header">
              <h3 className="um-panel-title">Notifications</h3>
              <button className="um-button um-button-secondary um-btn--compact"
                onClick={async () => { await api("/v1/notifications/read_all", { method: "POST" }); setUnread(0); setNotes(notes.map((n) => ({ ...n, read_at: "now" }))); }}>
                Mark all read
              </button>
            </div>
            <div className="um-panel-body" style={{ padding: 0 }}>
              {notes.map((n) => (
                <button key={n.id} type="button" onClick={() => openNote(n)}
                  style={{
                    display: "block", width: "100%", textAlign: "left", border: 0, cursor: "pointer",
                    padding: "10px 14px", background: n.read_at ? "transparent" : "var(--um-accent-050)",
                    borderBottom: "1px solid var(--um-gray-200)",
                  }}>
                  <div style={{ fontWeight: n.read_at ? 450 : 650, fontSize: 13 }}>{n.title}</div>
                  {n.body && <div className="um-muted" style={{ fontSize: 12, marginTop: 2 }}>{n.body}</div>}
                  <div className="um-muted um-mono" style={{ fontSize: 11, marginTop: 4 }}>
                    {n.kind} · {n.created_at?.slice(0, 10)}
                  </div>
                </button>
              ))}
              {notes.length === 0 && (
                <div className="um-muted" style={{ padding: 18 }}>No notifications.</div>
              )}
            </div>
          </div>
        )}
      </div>
      {user ? (
        <button
          type="button" className="um-userchip" title="Sign out"
          onClick={() => { clearTokens(); location.href = "/login"; }}
        >
          {user.first_name || user.email}
        </button>
      ) : (
        <Link className="um-userchip" href="/login">Sign in</Link>
      )}
    </nav>
    </>
  );
}

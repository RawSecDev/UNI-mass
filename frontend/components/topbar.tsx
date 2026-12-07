"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { clearTokens, hasOwnerBackup, restoreOwnerTokens } from "@/lib/api";
import { DutyClock } from "./dutyclock";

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
  const hidden = pathname.startsWith("/login") || pathname.startsWith("/claim") || pathname.startsWith("/landing");
  const [impersonating, setImpersonating] = useState(false);

  useEffect(() => {
    if (!hidden) setImpersonating(hasOwnerBackup());
  }, [hidden]);

  if (hidden) return null;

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
      <nav className="um-topbar um-topbar-minimal" aria-label="Portal utilities">
        <DutyClock />
      </nav>
    </>
  );
}

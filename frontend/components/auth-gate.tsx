"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { bootstrapAuth } from "@/lib/api";

const PUBLIC_PREFIXES = ["/login", "/claim", "/landing"];

function isPublic(pathname: string) {
  return PUBLIC_PREFIXES.some((p) => pathname.startsWith(p));
}

export function AuthGate({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const publicPath = isPublic(pathname);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (publicPath) {
      setReady(true);
      return;
    }
    let active = true;
    bootstrapAuth().then((ok) => {
      if (!active) return;
      if (!ok) {
        window.location.replace(pathname === "/" ? "/landing" : "/login");
        return;
      }
      setReady(true);
    });
    return () => { active = false; };
  }, [pathname, publicPath]);

  if (publicPath) return <>{children}</>;

  if (!ready) {
    return (
      <main className="um-authboot" aria-label="Loading UNI-MASS">
        <div className="um-authboot-card">
          <span className="um-brand-mark um-authboot-mark" aria-hidden="true" />
          <div className="um-authboot-title">UNI-MASS</div>
          <div className="um-authboot-sub">Restoring your secure session…</div>
          <div className="um-authboot-bar" aria-hidden="true"><span /></div>
        </div>
      </main>
    );
  }

  return <div className="um-portal-context">{children}</div>;
}

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { api, clearTokens } from "@/lib/api";
import { ThemeSwitch } from "./theme";

const NAV = [
  { href: "/", label: "Dashboard" },
  { href: "/pending", label: "My Pending" },
  { href: "/profile", label: "Profile" },
  { href: "/sar", label: "SAR" },
  { href: "/oric", label: "ORIC" },
  { href: "/admin", label: "Admin" },
];

export function Topbar() {
  const pathname = usePathname();
  const [user, setUser] = useState<any>(null);
  const [pending, setPending] = useState(0);

  useEffect(() => {
    api<any>("/v1/accounts/me/")
      .then(setUser)
      .catch(() => {});
    api<any>("/v1/workflow/inbox/?page_size=1")
      .then((d) => setPending(d.count ?? 0))
      .catch(() => {});
  }, []);

  return (
    <nav className="uaf-topbar" aria-label="Portal navigation">
      <Link className="uaf-brand" href="/">
        <span className="uaf-brand-mark" aria-hidden="true" />
        <span>UNI-MASS</span>
      </Link>
      <div className="uaf-nav">
        {NAV.map((n) => (
          <Link
            key={n.href}
            href={n.href}
            className={pathname === n.href ? "uaf-active" : undefined}
          >
            {n.label}
            {n.href === "/pending" && pending > 0 && (
              <span className="uaf-badge" style={{ marginLeft: 6 }}>
                {pending}
              </span>
            )}
          </Link>
        ))}
      </div>
      <ThemeSwitch />
      {user ? (
        <button
          type="button"
          className="uaf-userchip"
          title="Sign out"
          onClick={() => {
            clearTokens();
            location.href = "/login";
          }}
        >
          {user.first_name || user.email}
        </button>
      ) : (
        <Link className="uaf-userchip" href="/login">
          Sign in
        </Link>
      )}
    </nav>
  );
}
